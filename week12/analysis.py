"""Week 12 analysis for Kisan Madadgar. Reads YOUR session data; contains no example numbers.

Fill (templates are in sessions/):
  sessions/obs.csv      user,task,success,seconds,errors     one row per user x task (success 1/0)
  sessions/sus.csv      user,Q1..Q10                         answers 1-5, standard SUS order
  sessions/issues.csv   issue,severity_0_to_4,users_affected
  sessions/history.csv  Weeks 9-12 (add the Week 12 row)
  feedback_log.csv      written by app.py while people use the app

Run:  python analysis.py        (writes tables and a chart to analysis_output/)
"""
import os
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT = 'analysis_output'
os.makedirs(OUT, exist_ok=True)


def read(path):
    if not os.path.exists(path):
        sys.exit(f'Missing {path}')
    df = pd.read_csv(path)
    if df.empty:
        sys.exit(f'{path} has no rows yet: fill it with your real session data first.')
    return df


def sus_score(row):
    positive = sum(row[f'Q{i}'] - 1 for i in (1, 3, 5, 7, 9))
    negative = sum(5 - row[f'Q{i}'] for i in (2, 4, 6, 8, 10))
    return (positive + negative) * 2.5


def adjusted_wald(k, n, z=1.96):
    p = (k + z * z / 2) / (n + z * z)
    h = z * np.sqrt(p * (1 - p) / (n + z * z))
    return max(0.0, p - h), min(1.0, p + h)


# ---- 1. SUS -------------------------------------------------------------
sus = read('sessions/sus.csv').set_index('user')
sus['SUS'] = sus.apply(sus_score, axis=1)
print('SUS per user\n', sus['SUS'].to_string())
worst = sus['SUS'].idxmin()
print(f"\nMean SUS {sus['SUS'].mean():.1f} (about 68 is average); lowest {worst} at "
      f"{sus['SUS'].min():.1f}. Read {worst}'s notes before quoting the mean.\n")
sus.to_csv(f'{OUT}/sus_scored.csv')

# ---- 2. task success with intervals ---------------------------------------
obs = read('sessions/obs.csv')
table = []
for task, g in obs.groupby('task'):
    lo, hi = adjusted_wald(int(g.success.sum()), len(g))
    table.append({'task': task, 'users': len(g),
                  'success': f'{int(g.success.sum())}/{len(g)}',
                  '95% interval': f'{lo:.0%} to {hi:.0%}',
                  'median seconds': int(g.seconds.median()),
                  'mean errors': round(g.errors.mean(), 1)})
success = pd.DataFrame(table)
print(success.to_string(index=False), '\n')
success.to_csv(f'{OUT}/task_success.csv', index=False)

# ---- 3. issues: blockers first, then severity x users --------------------
issues = read('sessions/issues.csv')
issues['priority'] = issues.severity_0_to_4 * issues.users_affected
issues['blocker'] = issues.severity_0_to_4 == 4
issues = issues.sort_values(['blocker', 'priority'], ascending=[False, False])
print(issues.to_string(index=False), '\n')
issues.to_csv(f'{OUT}/issues_ranked.csv', index=False)

# ---- 4. app log ------------------------------------------------------------
if os.path.exists('feedback_log.csv'):
    log = pd.read_csv('feedback_log.csv')
    ans = log[log.kind == 'answer'].copy()
    ans['sec'] = ans.extra.str.rstrip('s').astype(float)
    rate = log[log.kind == 'rating']
    print(f"App log: {len(ans)} questions | latency p50 {ans.sec.median():.1f}s, "
          f"p95 {ans.sec.quantile(.95):.1f}s | thumbs-up "
          f"{(rate.extra == 'up').mean() if len(rate) else float('nan'):.0%} of {len(rate)} | "
          f"errors {(log.kind == 'error').sum()} | confirmed/cancelled "
          f"{(log.kind == 'action').sum()}/{(log.kind == 'action_cancelled').sum()}\n")
else:
    print('No feedback_log.csv yet (run the app and let users try it).\n')

# ---- 5. quality over Weeks 9-12 ------------------------------------------------
hist = read('sessions/history.csv')
cols = ['facts_correct', 'retrieval_recall', 'agent_task_success']
ax = hist.set_index('week')[cols].plot(marker='o', figsize=(7, 4))
ax.set_ylim(0, 1.05)
ax.set_xticks(hist.week.tolist())
ax.set_ylabel('share')
ax.set_title('Kisan Madadgar: quality, Weeks 9 to 12')
plt.savefig(f'{OUT}/quality_weeks_9_12.png', dpi=150, bbox_inches='tight')
print(hist.drop(columns=['note'], errors='ignore').to_string(index=False))
print(f'\nSaved tables and chart to {OUT}/')
