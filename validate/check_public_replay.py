"""Recount released CSV costs and dominance under the study's named price rules.

Uses no model outputs, dataset rows or producer imports. Costs and accuracies are historical released
points; this check does not estimate new accuracy or reproduce the local generation experiments.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import math

PKG = Path(__file__).resolve().parents[1]
TIER1 = ('Meta-Llama-3-8B-Instruct-Lite', 'Meta-Llama-3.1-8B-Instruct-Turbo', 'gemma-2-9b-it')
TIER2 = ('Qwen2-72B-Instruct', 'gemma-2-27b-it', 'Meta-Llama-3.1-70B-Instruct-Turbo')


def verify():
    replay = json.loads((PKG / 'results/baseline/b1b2.json').read_text())['b1']
    dominance = json.loads((PKG / 'results/amendment-5/dominance.json').read_text())
    checks = []

    def check(name, good):
        checks.append({'check': name, 'passed': bool(good)})
        if not good:
            raise ValueError(name)

    def equal(a, b):
        return math.isfinite(a) and math.isfinite(b) and math.isclose(a, b, rel_tol=0, abs_tol=1e-12)

    for task, expected_hash in replay['csv_sha256'].items():
        path = PKG / 'vendor/released-results' / f'single_models_{task}.csv'
        check(f'{task}: pinned CSV', hashlib.sha256(path.read_bytes()).hexdigest() == expected_hash)
        with path.open() as stream:
            rows = {x['model']: {'cost': float(x['cost']), 'accuracy': float(x['accuracy'])} for x in csv.DictReader(stream)}
        t1 = sum(rows[x]['cost'] for x in TIER1)
        t2 = sum(rows[x]['cost'] for x in TIER2)
        w = rows['CoE 2-level']['cost'] / rows['Meta-Llama-3.1-70B-Instruct-Turbo']['cost']

        def abc_cost(level, rule):
            released = rows[f'CoE {level}-level']['cost']
            if rule == 'released':
                return released
            if rule == 'cheapest_complete':
                return 0.7 * t1 + released
            return t1 + (w * t2 if level == 3 else 0) + released

        selected = [x for x in replay['table'] if x['task'] == task]
        check(f'{task}: eight comparisons', len(selected) == 8)
        for row in selected:
            level = row['level']
            base = rows[f"{row['baseline']} {level}-level"]['cost']
            released = abc_cost(level, 'released')
            complete = abc_cost(level, 'complete')
            expected = {'baseline_cost': base, 'abc_released_cost': released, 'abc_complete_cost': complete,
                        'released_ratio': base / released, 'complete_ratio': base / complete}
            for field, value in expected.items():
                check(f"{task}:{row['baseline']}:{level}:{field}", equal(row[field], value))
        for row in (x for x in dominance['dominance'] if x['task'] == task):
            level = row['level']
            accuracy = rows[f'CoE {level}-level']['accuracy']
            check(f'{task}:{level}:released accuracy', equal(accuracy, row['abc_accuracy']))
            for rule in ('released', 'complete', 'cheapest_complete'):
                cost = abc_cost(level, rule)
                check(f'{task}:{level}:{rule}:cost', equal(cost, row['abc_cost'][rule]))
                expected = {}
                for name, candidate in rows.items():
                    candidate_cost = candidate['cost']
                    label = name
                    if name.startswith('CoE '):
                        candidate_cost = abc_cost(int(name.split()[1].split('-')[0]), rule)
                        label = name.replace('CoE ', 'ABC ', 1)
                    if (candidate_cost <= cost and candidate['accuracy'] >= accuracy
                            and (candidate_cost < cost or candidate['accuracy'] > accuracy)):
                        expected[label] = (candidate_cost, candidate['accuracy'])
                got = {x['config']: (x['cost'], x['accuracy']) for x in row['dominated_by'][rule]}
                check(f'{task}:{level}:{rule}:dominators', set(got) == set(expected) and all(equal(a, b) for key in got for a, b in zip(got[key], expected[key])))
                check(f'{task}:{level}:{rule}:flag', row['dominated'][rule] is bool(expected))
    return {'scope': __doc__.strip(), 'passed': True, 'checks': len(checks), 'comparisons': 32, 'dominance_cases': 8,
            'price_rules': ['released', 'complete', 'cheapest_complete'], 'records': checks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='New output JSON path; existing files are refused')
    args = parser.parse_args()
    if args.out and args.out.exists():
        parser.error('refusing to overwrite existing output')
    result = verify()
    if args.out:
        with args.out.open('x') as stream:
            json.dump(result, stream, indent=2)
            stream.write('\n')
    print(f"Public replay PASS: {result['checks']} checks, 32 comparisons, 8 dominance cases; no model calls")


if __name__ == '__main__':
    main()
