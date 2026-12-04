"""Create deterministic synthetic fixtures and review reports. No external packages."""
import copy
import csv
import shutil
from pathlib import Path
from validate import ROOT, FIELDS, STAGES, run


def fixtures():
    rows = []
    for partner, campaign, product in [('affiliate_a','spring_core','core'), ('affiliate_b','spring_rewards','rewards')]:
        for journey, stages in [('01',4), ('02',3), ('03',2), ('04',1)]:
            for index, stage in enumerate(STAGES[:stages]):
                rows.append(dict(event_id=f'{partner}_{journey}_{index}', journey_id=f'{partner}_{journey}', event_type=stage,
                                 event_time=f'2026-03-02T10:{index*10:02}:00Z', partner_id=partner, campaign_id=campaign, product_id=product))
    cases = {'healthy': rows}
    def changed(name):
        cases[name] = copy.deepcopy(rows)
        return cases[name]
    changed('duplicate-event').append(copy.deepcopy(rows[0]))
    changed('missing-partner')[2]['partner_id'] = ''
    changed('wrong-mapping')[1]['campaign_id'] = 'unapproved_campaign'
    changed('out-of-order')[2]['event_time'] = '2026-03-02T10:05:00Z'
    changed('missing-predecessor').pop(2)
    changed('stale-test')[0]['event_time'] = '2026-02-28T10:00:00Z'
    cases['missing-coverage'] = [r for r in copy.deepcopy(rows) if not (r['partner_id']=='affiliate_b' and r['event_type']=='funded')]
    broken = changed('combined-defects')
    broken[2]['partner_id'] = ''
    broken[1]['campaign_id'] = 'unapproved_campaign'
    broken[3]['event_time'] = '2026-03-02T10:01:00Z'
    broken.append(copy.deepcopy(rows[0]))
    return cases


if __name__ == '__main__':
    (ROOT / 'data').mkdir(exist_ok=True)
    examples = (ROOT / 'examples').resolve()
    # Only known generated scenario subfolders under this project's examples directory.
    for name, rows in fixtures().items():
        source = ROOT / 'data' / (name + '.csv')
        with source.open('w', newline='', encoding='utf-8') as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        target = (examples / name).resolve()
        if target.parent != examples or examples.parent != ROOT.resolve():
            raise ValueError('Unexpected generated output path')
        if target.exists():
            shutil.rmtree(target)
        code = run(source, ROOT / 'campaign.json', target)
        expected = 0 if name=='healthy' else 1
        assert code == expected, (name, code)
        print(f'{name}: {"READY FOR HUMAN REVIEW" if code==0 else "BLOCKED"}')
