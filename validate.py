"""Validate synthetic campaign events and write a reviewable launch decision. Python 3.10+."""
import argparse
import csv
import html
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIELDS = ['event_id', 'journey_id', 'event_type', 'event_time', 'partner_id', 'campaign_id', 'product_id']
STAGES = ['click', 'application', 'approval', 'funded']


def validate(source, config):
    """Return all blocking exceptions; never silently repair or deduplicate data."""
    exceptions = []
    def fail(check, record, detail):
        exceptions.append(dict(check=check, record=record, detail=detail))
    with open(source, newline='', encoding='utf-8-sig') as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != FIELDS:
            fail('schema', 'file', 'Expected exact columns: ' + ', '.join(FIELDS))
            return exceptions, [], {}
        rows = list(reader)
    if not rows:
        fail('nonempty', 'file', 'No events supplied')
    db = sqlite3.connect(':memory:')
    db.row_factory = sqlite3.Row
    db.execute('CREATE TABLE events (row_num INTEGER, event_id TEXT, journey_id TEXT, event_type TEXT, event_time TEXT, partner_id TEXT, campaign_id TEXT, product_id TEXT)')
    from datetime import datetime, timezone
    def timestamp(value):
        moment = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if moment.tzinfo is None:
            raise ValueError('Timezone required')
        return moment.astimezone(timezone.utc)
    start, end = timestamp(config['window_start']), timestamp(config['window_end'])
    valid_rows = []
    for number, row in enumerate(rows, 2):
        label = str(number)
        if None in row or any(v is None for v in row.values()):
            fail('row_shape', label, 'Wrong number of CSV fields')
            continue
        row = {k: v.strip() for k, v in row.items()}
        if any(not value for value in row.values()):
            fail('required_fields', label, 'Every field is required')
        if row['event_type'] not in STAGES:
            fail('event_type', label, 'Unsupported event: ' + row['event_type'])
        try:
            moment = timestamp(row['event_time'])
            row['event_time'] = moment.isoformat()
            if not start <= moment <= end:
                fail('test_window', label, 'Event outside inclusive configured UTC test window')
        except (ValueError, TypeError):
            fail('timestamp', label, 'Invalid timestamp or missing timezone')
            row['event_time'] = ''
        valid_rows.append(row)
        db.execute('INSERT INTO events VALUES (?,?,?,?,?,?,?,?)', [number] + [row[k] for k in FIELDS])
    # Configuration tuples are the authoritative campaign attribution contract.
    db.execute('CREATE TABLE mappings (partner_id TEXT, campaign_id TEXT, product_id TEXT)')
    db.executemany('INSERT INTO mappings VALUES (?,?,?)', [(m['partner_id'], m['campaign_id'], m['product_id']) for m in config['mappings']])
    checks = json.loads((ROOT / 'checks.json').read_text(encoding='utf-8'))
    sql_text = (ROOT / 'checks.sql').read_text(encoding='utf-8')
    for block in sql_text.split('-- CHECK: ')[1:]:
        name, query = block.split('\n', 1)
        for result in db.execute(query):
            fail(name.strip(), str(result['record']), str(result['detail']))
    for mapping in config['mappings']:
        key = tuple(mapping[k] for k in ['partner_id', 'campaign_id', 'product_id'])
        for stage in STAGES:
            count = db.execute('SELECT COUNT(*) FROM events WHERE partner_id=? AND campaign_id=? AND product_id=? AND event_type=?', key + (stage,)).fetchone()[0]
            if count < config['minimum_events_per_stage']:
                fail('coverage', '/'.join(key), f'{stage}: {count} events; minimum {config["minimum_events_per_stage"]}')
    summary = [dict(r) for r in db.execute('SELECT partner_id, campaign_id, product_id, event_type, COUNT(*) AS events FROM events GROUP BY 1,2,3,4 ORDER BY 1,2,3,4')]
    db.close()
    return exceptions, summary, dict(rows=len(rows), journeys=len({r['journey_id'] for r in valid_rows}), checks=checks)


def run(source, config_path, output):
    config = json.loads(Path(config_path).read_text(encoding='utf-8'))
    exceptions, summary, metadata = validate(source, config)
    output = Path(output)
    # Exclusive creation preserves evidence and prevents stale READY artifacts.
    output.mkdir(parents=True, exist_ok=False)
    status = 'READY FOR HUMAN REVIEW' if not exceptions else 'BLOCKED'
    report = dict(status=status, synthetic=True, source=Path(source).name, config=config,
                  metadata=metadata, exceptions=exceptions, event_counts=summary)
    (output / 'validation.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    with (output / 'exceptions.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=['check', 'record', 'detail'])
        writer.writeheader()
        writer.writerows(exceptions)
    escape = lambda value: html.escape(str(value))
    exception_rows = ''.join('<tr>' + ''.join(f'<td>{escape(row[k])}</td>' for k in ['check','record','detail']) + '</tr>' for row in exceptions)
    count_rows = ''.join('<tr>' + ''.join(f'<td>{escape(row[k])}</td>' for k in ['partner_id','campaign_id','product_id','event_type','events']) + '</tr>' for row in summary)
    readiness = 'Technical checks passed. A named business and technical reviewer must still authorize launch.' if not exceptions else 'Resolve exceptions, rerun the full test export, and obtain reviewer approval before launch.'
    page = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Campaign launch validation</title><style>
    *{box-sizing:border-box}body{margin:0;background:#eef3f5;color:#19343b;font:16px/1.6 system-ui,sans-serif}main{max-width:1120px;margin:auto;padding:40px 24px}header,section{background:white;padding:28px;border-radius:14px;margin-bottom:22px}header{border-top:6px solid #087f80}h1{font-size:36px;line-height:1.2;margin:12px 0}h2{margin-top:0}.eyebrow{color:#087f80;letter-spacing:2px;font-size:12px;font-weight:750}.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.card{background:#fff;padding:22px;border-radius:12px;margin-bottom:22px}.value{display:block;font-size:28px;font-weight:750}.badge{display:inline-block;background:STATUSCOLOR;color:white;border-radius:6px;padding:6px 12px;font-weight:700}table{border-collapse:collapse;width:100%;font-size:14px}td,th{text-align:left;padding:12px;border-bottom:1px solid #d9e3e5;vertical-align:top}.scroll{overflow:auto}small{color:#526a70}a{color:#087f80}@media(max-width:650px){.cards{grid-template-columns:1fr}h1{font-size:28px}main{padding:18px 12px}}
    </style><main><header><div class="eyebrow">SYNTHETIC DATA · SQL + PYTHON · CAMPAIGN OPERATIONS</div><h1>Campaign Tracking &amp; Launch Validation</h1><p>Can we trust the campaign tracking before launch?</p><span class="badge">STATUS</span><p>READINESS</p><small>Source: SOURCE · Test window: WINDOW</small></header>
    <div class="cards"><div class="card">Input events<span class="value">ROWS</span></div><div class="card">Journeys<span class="value">JOURNEYS</span></div><div class="card">Blocking exceptions<span class="value">EXCEPTIONS</span></div></div>
    <section><h2>Launch decision</h2><p>This report assesses the supplied test export against a configured tracking contract. READY is eligibility for review, never automatic launch authorization.</p><p>Required human review: campaign requirements, approved offer and creative, customer communication behavior, tracking coverage, and rollback ownership. Those operational checks are not performed by this script.</p></section>
    <section><h2>Exceptions</h2><p>One defect may trigger several checks. Counts represent exceptions, not unique broken events.</p><div class="scroll"><table><thead><tr><th>Check</th><th>Record / journey</th><th>Finding</th></tr></thead><tbody>EXCEPTIONTABLE</tbody></table></div></section>
    <section><h2>Observed test coverage</h2><p>Raw event counts for diagnosis. Blocked data must not be used for conversion or performance claims.</p><div class="scroll"><table><thead><tr><th>Partner</th><th>Campaign</th><th>Product</th><th>Stage</th><th>Events</th></tr></thead><tbody>COUNTTABLE</tbody></table></div></section>
    <section><h2>Scope and limitations</h2><p>All records are synthetic. No employer data, proprietary implementation, customer information, or production deployment. The test contract requires one event per stage per journey; legitimate retries or multiple applications require a different contract. Passing checks cannot prove upstream completeness or correct real-world attribution.</p><a href="validation.json">Validation evidence</a> · <a href="exceptions.csv">Exception log</a></section></main></html>'''
    replacements = dict(STATUSCOLOR='#a63932' if exceptions else '#087f80', STATUS=escape(status), READINESS=escape(readiness), SOURCE=escape(Path(source).name), WINDOW=escape(config['window_start']+' to '+config['window_end']), ROWS=metadata.get('rows',0), JOURNEYS=metadata.get('journeys',0), EXCEPTIONS=len(exceptions), EXCEPTIONTABLE=exception_rows or '<tr><td colspan="3">No exceptions detected.</td></tr>', COUNTTABLE=count_rows)
    # Replace long tokens first to avoid EXCEPTIONS changing EXCEPTIONTABLE, etc.
    for token in sorted(replacements, key=len, reverse=True):
        page = page.replace(token, str(replacements[token]))
    (output / 'index.html').write_text(page, encoding='utf-8')
    (output / 'decision.md').write_text(f'# Campaign launch validation\n\n**{status}**\n\n{readiness}\n\nBlocking exceptions: {len(exceptions)}. All data are synthetic.\n\nReview validation.json and exceptions.csv. Technical readiness is not launch authorization.\n', encoding='utf-8')
    return 1 if exceptions else 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True)
    parser.add_argument('--config', default=str(ROOT / 'campaign.json'))
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    raise SystemExit(run(args.source, args.config, args.out))
