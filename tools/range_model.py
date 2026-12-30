"""Pure, read-only frequency model. No model/firmware heuristics or settings writes.
Native UI integration may use a reconciliation result only after confirming the stock
option-to-policy mapping and each option's actual numeric unit, not its label.
"""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import csv
import io
import re
import json
import sys

HEADER = ('kind','policy','cpu_ids','unit','source','choices','hardware_min','hardware_max','effective_min','effective_max','status')
MULTIPLIER = {'Hz': 1, 'kHz': 1_000, 'MHz': 1_000_000}

def as_hz(value, unit):
    if unit not in MULTIPLIER or isinstance(value, bool):
        raise ValueError('unknown unit or non-numeric value')
    text = str(value)
    if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', text) or len(text) > 20:
        raise ValueError('invalid frequency')
    try: number = Decimal(text) * MULTIPLIER[unit]
    except InvalidOperation as exc: raise ValueError('invalid frequency') from exc
    if number <= 0 or number != number.to_integral_value():
        raise ValueError('frequency must be an exact positive number of Hz')
    return int(number)

def mhz_label(hz):
    text = format(Decimal(hz) / Decimal(1_000_000), 'f')
    return (text.rstrip('0').rstrip('.') if '.' in text else text) + ' MHz'

def optional_hz(s, unit):
    return None if s == '-' else as_hz(s, unit)

@dataclass(frozen=True)
class Policy:
    kind: str
    name: str
    cpus: tuple
    source: str
    steps_hz: tuple
    hardware_min: int | None
    hardware_max: int | None
    effective_min: int | None
    effective_max: int | None
    status: str


def parse_table(text):
    reader = csv.DictReader(io.StringIO(text), delimiter='\t')
    if tuple(reader.fieldnames or ()) != HEADER:
        raise ValueError('unexpected frequency table schema')
    seen = set(); result = []
    for row in reader:
        kind, name, unit = row['kind'], row['policy'], row['unit']
        if kind not in ('cpu','gpu') or unit != ('kHz' if kind == 'cpu' else 'Hz') or not re.fullmatch(r'[a-z0-9_-]+', name):
            raise ValueError('invalid policy')
        if (kind,name) in seen: raise ValueError('duplicate policy')
        seen.add((kind,name)); status=row['status']
        if status not in ('available','unavailable_native_fallback'): raise ValueError('unknown table status')
        cpu_ids = () if row['cpu_ids']=='-' else tuple(int(x) for x in row['cpu_ids'].split(','))
        if len(set(cpu_ids)) != len(cpu_ids) or any(x<0 for x in cpu_ids): raise ValueError('invalid CPU IDs')
        steps = () if row['choices']=='-' else tuple(as_hz(x, unit) for x in row['choices'].split(','))
        if bool(steps)!=(status=='available') or steps != tuple(sorted(set(steps))): raise ValueError('invalid or incomplete table')
        lo,hi,elo,ehi = (optional_hz(row[k],unit) for k in ('hardware_min','hardware_max','effective_min','effective_max'))
        if lo is not None and hi is not None and lo>hi:raise ValueError('invalid hardware range')
        if any((lo is not None and x<lo) or (hi is not None and x>hi) for x in steps):raise ValueError('step outside hardware range')
        # Effective caps can change asynchronously; preserve for diagnostics, never use to invent steps.
        result.append(Policy(kind,name,cpu_ids,row['source'],steps,lo,hi,elo,ehi,status))
    return result


def display_model(p):
    """Actual hardware list for display only. Not proof stock GameSpace accepts each step."""
    return {'kind':p.kind,'policy':p.name,'cpu_ids':list(p.cpus),'status':p.status,
            'choices':[{'hz':x,'label':mhz_label(x)} for x in p.steps_hz],
            'hardware_min_hz':p.hardware_min,'hardware_max_hz':p.hardware_max,
            'effective_min_hz':p.effective_min,'effective_max_hz':p.effective_max}


def reconcile(p, native_options, *, confirmed_policy_mapping=False, confirmed_units=False):
    """Require proven mapping; options are explicit stock numeric values + original opaque token.
    Keep original token/index with its frequency. Never replace a token with a display label.
    A hardware-only step is reported, not inserted into GameSpace without native acceptance.
    """
    fallback={'decision':'keep_native','options':native_options,'hardware_only_hz':list(p.steps_hz)}
    if not confirmed_policy_mapping or not confirmed_units or not p.steps_hz:
        return dict(fallback, reason='mapping_or_table_unverified')
    if not isinstance(native_options,list) or not native_options:
        return dict(fallback,reason='native_table_missing')
    parsed=[];known=set();tokens=set()
    try:
        for item in native_options:
            token=item['token']; val=as_hz(item['value'],item['unit'])
            if not isinstance(token,(str,int)) or isinstance(token,bool) or token in tokens or val in known:
                raise ValueError('ambiguous token or value')
            tokens.add(token);known.add(val);parsed.append((item,val))
    except (TypeError,KeyError,ValueError,AttributeError):return dict(fallback,reason='native_table_invalid')
    allowed=set(p.steps_hz)
    kept=[dict(item,actual_hz=val,display_label=mhz_label(val)) for item,val in parsed if val in allowed]
    if not kept:return dict(fallback,reason='no_exact_match')
    return {'decision':'compatible_subset_only','options':kept,'excluded_native_hz':sorted(known-allowed),
            'hardware_only_hz':sorted(allowed-known),'reason':'verified_exact_frequency_match_only'}

if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('Usage: python range_model.py frequency-table.tsv')
    with open(sys.argv[1],encoding='utf-8') as f:
        print(json.dumps({'policies':[display_model(p) for p in parse_table(f.read())],
                          'note':'Display model only; not a GameSpace modification.'},indent=2))
