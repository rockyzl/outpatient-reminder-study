# Who gets the last reminder call?

[Open the interactive study](https://rockyzl.github.io/outpatient-reminder-study/) · [中文演示](https://rockyzl.github.io/outpatient-reminder-study/#zh) · [Methods and controls](ORIGINAL.md)

A clinic has fewer reminder calls than appointments. Walk through three fictional bookings, then replay 20,509 eligible patient-days across eight dates in a [public Brazilian dataset](https://www.kaggle.com/datasets/joniarroba/noshowappointments). Choose a daily budget and see which missed visits each list would have identified. No one was contacted.

## What would I try first?

At 100 calls a day, start local testing with a simple history rule. It found five more misses than the updated model, but both left everyone with no visible history out of the list. Reconsider if staff can make 200 calls or if access for those without prior records matters. These comparisons are too short to support deployment.

| Daily slots | Wait | History rule | Original boosted trees | Trees with recent visits |
|---|---:|---:|---:|---:|
| 50 | 117 | 180 | 178 | 180 |
| 100 | 219 | 329 | 317 | 324 |
| 200 | 449 | 577 | 605 | 588 |
| 100 with slots reserved by daily group size | 228 | 296 | 292 | 300 |

Entries count later missed patient-days among those selected. Each patient can use one slot per day. A miss means they missed every eligible visit that day. Outcomes under usual care cannot establish which absences a call would prevent.

## What changed in the follow-up?

* **Timing.** Add time since the last recorded visit day, its outcome, a recent visit count, a recent miss count and a missing-history flag. Use only prior days from D−14 through D−3 for the recent counts. Sort rows deterministically and disable early stopping. At 100 slots the stabilized original model scored 318 and the update 324. See [the follow-up plan](PLAN.md) and [checks](comparison.json).
* **Probability quality.** Brier loss fell from 0.195347 to 0.194747. A constant score at the refit-period miss rate gave 0.195020. AUC changed from 0.560944 to 0.560527. A small change in Brier loss does not validate individual probabilities.
* **Coverage.** There were 8,745 patient-days without visible history. At 100 calls per day, reserving slots in proportion to each day's group sizes allocated 341 of 800 to this group. The updated model found 94 misses in those 341 versus 87.3 expected when picking randomly within each day's group. The conditional standard deviation is 7.9 under independent daily random draws without replacement. The difference is small relative to that variation.
* **Data arrival.** Delaying earlier outcomes by four extra days while keeping the fitted model fixed dropped the updated model from 324 to 310. The count with no visible history rose from 8,745 to 9,301. This is a simulated data delay.
* **Uncertainty.** The update reuses the original test dates and is exploratory. On three earlier validation dates it identified 133 misses versus 143 for the original model. Reassess on fresh dates and sites. Any pilot should preserve usual service and compare additional calls against a concurrent randomized control.

## Run locally

Read [the original protocol](PROTOCOL.md) and [reproduction instructions](ORIGINAL.md). Use Python 3.12 and the pinned packages. Download the source zip separately or omit the path to request it from Kaggle. No source records, participant keys, account information or credentials are bundled.

```sh
python -m pip install -r requirements.txt
python compare.py /path/to/records.zip
python build.py
python check_results.py
```

Open index.html locally. The demo has no backend, tracking or remote script dependencies.
