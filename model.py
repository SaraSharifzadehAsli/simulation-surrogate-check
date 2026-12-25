"""The workshop model: the course project's policy code, corrected, with one random stream per source.

The course code is not in this repository. This file reads it from a folder given on the command
line (the folder that holds Policy_Code_*.py) and patches it in memory, exactly as crn.py in the
earlier common-random-numbers study does:
  1. one random stream per source of randomness (9 sources), seeded per replication;
  2. the repair-time rule at A and B becomes a parameter (REPAIR);
  3. both verification errors are corrected: an interrupted service is no longer pushed back twice,
     and the busy-time counter restarts when a service starts at the end of a repair;
  4. no Excel trace; simulation() returns its outputs.
build() is copied from crn.py; only the corrected variant is kept.

Self-check:  .venv/bin/python model.py <course code folder>
It reruns the current and the proposed repair plans for replications 1 to 100 and compares the
mean wait at A with the values crn.py reported (84.22 and 80.32 minutes).
"""
import glob, random, re, sys

EVENTS = ['EntranceA', 'EntranceB', 'End of ServiceA', 'End of ServiceB', 'End of ServiceC',
          'Start FailureA', 'Start FailureB', 'End of FailureA', 'End of FailureB']


def build(course_dir):
    src = glob.glob(course_dir.rstrip('/') + '/Policy_Code_*.py')
    if not src:
        sys.exit(f'No Policy_Code_*.py in {course_dir}: give the folder with the course code.')
    code = open(src[0], encoding='utf-8').read().replace('import xlsxwriter as xw', '')
    for m in 'AB':                       # stop the search once the interrupted service is rescheduled
        pat = re.compile(r"(                        future_event_list\.append\(new_event\)[^\n]*\n)(        state\['QFailure" + m + r"'\] = 1\n)")
        code, k = pat.subn(lambda mo: mo.group(1) + '                break\n' + mo.group(2), code)
        assert k == 1
    code = code.replace('rand_num = random.random()', 'rand_num = RNG[event_type].random()')
    start = code.index('    elif event_type == "End of FailureA":')        # repair-time rule becomes a parameter
    end = code.index('    new_event = {\'Event Type\': event_type,\n                 \'Event Time\': event_time}')
    code = code[:start] + '''    elif event_type in ("End of FailureA", "End of FailureB"):
        event_time = clock + round(REPAIR(event_type, clock, rand_num), 3)

''' + code[end:]
    for m in 'AB':                       # a service that starts when a repair ends restarts the busy timer
        old = f"           state['Queue{m}'].remove(first_in_queue)\n           state['Server{m}'] = 1\n"
        assert code.count(old) == 1
        code = code.replace(old, old + f"           data['Server{m} Timer'] = clock\n")
    code = re.sub(r'    workbook = xw\.Workbook\(.*?\n    worksheet = .*?\n', '', code)
    code = code.replace('            output_excel(worksheet, future_event_list, state, cumulative_stat, row_num, data)  # Use the xlsxwriter Module\n', '')
    i = code.index('    # Print Outputs')
    j = code.index('max_fel = 0')
    code = code[:i] + '''    leftA = len(state['QueueA'])
    totW = sum(cumulative_stat[k] for k in ('QueueA Waiting Time', 'QueueB Waiting Time', 'QueueCA Waiting Time', 'QueueCB Waiting Time'))
    return dict(wqA=queue_waiting_timeA, wqB=queue_waiting_timeB, wqC=queue_waiting_timeC, uA=server_utilA,
                intA=data['Discontinued ServiceA'], leftA=leftA, done=number_of_final_cust, totW=totW,
                arrived=len(data['Customers']))

''' + code[j:]
    return compile(code[:code.index('simulation(int(input(')], 'policy_model', 'exec')


def run(code, plan, seed, T=4320):
    """One 3-day replication. plan(event, clock, u) returns a repair time; streams are seeded by `seed`,
    so two plans run with the same seed share every random number (common random numbers)."""
    ns = {'RNG': {e: random.Random(seed * 100 + k) for k, e in enumerate(EVENTS)}, 'REPAIR': plan}
    exec(code, ns)
    return ns['simulation'](T)


def current_plan(ev, clock, u):          # the course model's repair times
    return 1 + 28 * u if ev == "End of FailureA" else 2 + 16 * u


def proposed_plan(ev, clock, u):         # the course's proposed plan: faster team on day 2 only
    day2 = 1440 < clock <= 2880
    if ev == "End of FailureA":
        return 1 + 14 * u if day2 else 3 + 28 * u
    return 2 + 12 * u if day2 else 6 + 14 * u


def crew_plan(f):
    """Plan family of this study. f = (f1, f2, f3): share of one repair crew that stands by at machine A
    on day 1, 2 and 3; the rest stands by at B. Repair speed is taken as proportional to the crew share,
    so the course model's repair times are divided by 2 * share: f = (0.5, 0.5, 0.5) is the current plan.
    The day is read from the clock when the repair starts, with the same boundaries as the course's
    proposed plan (day 2 = 1440 < clock <= 2880)."""
    f1, f2, f3 = f
    def plan(ev, clock, u):
        s = f1 if clock <= 1440 else (f2 if clock <= 2880 else f3)
        if ev == "End of FailureA":
            return (1 + 28 * u) / (2 * s)
        return (2 + 16 * u) / (2 * (1 - s))
    return plan


def wait_per_order(r):
    """Output of this study: total waiting time of all orders in queues A, B and C (the paper's measure),
    divided by the number of orders that arrived. Under common random numbers every plan gets the same
    arrivals in a replication, so this is the total divided by the same number for every plan."""
    return r['totW'] / r['arrived']


if __name__ == '__main__':
    code = build(sys.argv[1])
    for name, plan, ref in (('current', current_plan, 84.22093731122682), ('proposed', proposed_plan, 80.31502322877961)):
        m = sum(run(code, plan, r)['wqA'] for r in range(1, 101)) / 100
        print(f'{name:8} plan, replications 1-100: mean wait at A {m:.4f} min (crn.py: {ref:.4f}); same: {abs(m - ref) < 1e-9}')
