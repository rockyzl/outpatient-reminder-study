# Who gets an extra reminder call?

Open [the bilingual demo](index.html) offline in a browser. Choose June 2, then all eight dates. Compare 100 and 200 slots. The three Thursday examples are fictional profiles scored by the fitted model. The updated demo adds a recent-history model and lets you reserve slots.

This historical simulation uses the [Brazilian public appointment dataset](https://www.kaggle.com/datasets/joniarroba/noshowappointments). No health system supplied private data or commissioned the project. The daily call budgets are illustrative. All routine reminders and appointments are kept in the proposed design. Nobody was contacted.

## What a scheduler can learn

The list would be prepared one day before a visit. Include bookings made at least two calendar days ahead. At most one contact per person per date. Count a miss if all of that person's eligible appointments that day were missed. Prior days count only if at least three days before the target date. Days with any attendance count as attended. The same person may return on a later date. Earlier test dates can supply history as it matures. This is an ongoing-service scenario and does not measure generalization to entirely unfamiliar patients.

| Daily capacity | Total slots | Longest wait | Prior history | Boosted trees | Days trees beat history |
|---:|---:|---:|---:|---:|---:|
| 50 | 400 | 117 | 180 | 178 | 3/8 |
| 100 | 800 | 219 | 329 | 317 | 4/8 |
| 200 | 1,600 | 449 | 577 | 605 | 7/8 |

Values count later missed patient-days among the selections. At the primary 100 per day the history rule found 41.1 misses per 100 selections and boosted trees found 39.6. The model reached only 317 of 5,397 misses (5.9%). The methods shared 454 selections and 200 misses. In the other 346 slots per list, history found 129 versus 117 for trees. In daily positions 101 to 200 the comparison changed to 248 versus 288. After removing any one date, the difference for trees versus history ranges from -18 to -2 at 100 daily and +19 to +36 at 200 daily. This is a sensitivity check. Eight dates from a single short period cannot establish a durable advantage.

**Coverage.** The records start in late April. Patients with no previous visit visible in this window made up 8,745 of 20,509 eligible test patient-days, with 2,242 later misses. At 100 per day they received 0 slots from history and 0 from boosted trees. After seeing this result we reserved slots in proportion to their daily share. The two pools were ranked separately. This gave the group 341 of 800 slots. For history the swap added 90 misses and displaced 123, yielding 296 overall. For boosting the comparable counts were 95 and 120, yielding 292 overall. This exploratory policy needs evaluation on other dates. Coverage alone does not measure fairness or intervention benefit.

**Design.** The source contained 110,527 appointments. Exclude five negative waits and 43,776 short-notice bookings from eligibility. Collapse 66,746 appointments into 63,444 patient-days. Past visits may include short-notice bookings. No geography, medical details, demographic attributes or reminder status enter the model. A one-way mapping of the first appointment key breaks ties. The history score is (missed days + 1) / (prior days + 4). Unknown history starts at 25%. Break ties by longest wait, then the deterministic key. Boosted trees use the score, prior counts, weekday, longest and shortest waits and number of eligible visits.

| Stage | Dates in 2016 | Patient-days | Action |
|---|---|---:|---|
| Fit | Apr 29 to May 17 | 31,248 | Train logistic regression and histogram gradient boosting |
| Select | May 20 to 25 | 6,700 | Compare top 100 on three dates. Trees found 143, logistic regression 129 |
| Refit | Apr 29 to May 25 | 42,935 | Use matured labels, including intervening dates. The refit overlaps training and validation |
| Test | May 30 to Jun 8 | 20,509 | Score eight dates with fixed weights, updating matured history only |

**Reliability.** The frozen run in measured.json is reproducible in the specified environment. verify.py reimplements feature and target construction independently, checks all 63,444 records and changes future attendance to check that earlier features remain fixed. It reuses the same model-fitting function. Ordering rows differently can shift the library's internal early-stopping sample and move the result from 317 to 322. The post hoc run in stress.py sorts deterministically and disables early stopping. Reversing training input then gives identical predictions, and its hit counts are 180, 318 and 605 at the three capacities. These checks do not replace the main estimates.

AUC was 0.561. The original Brier loss of 0.195347 was worse than the constant refit-period rate (0.195020). The hindsight test rate would yield 0.193903 but is unavailable at decision time. Scores should be treated as experimental rankings. The initial multi_dates slice includes all eight dates because each contains at least one repeat. See stress.json for the corrected within-list split at 100 daily. Among 993 multi-visit patient-days there were 237 misses, of which the history rule identified 23 in 56 slots and trees identified 27 in 84. The separate no_prior and known slices in measured.json give each subgroup its own hypothetical budget. Use verified.json for actual group representation in the combined list.

**Next decision.** Historical SMS and other outreach may have affected the labels. A risk score cannot tell us whose attendance would change after a call. Start with local shadow evaluation, then a properly approved randomized pilot with a concurrent usual-care arm, as outlined in the brief. No claim of prevented absences, savings or clinical impact is supported here.

## Reproduce

Use Python 3.11 or 3.12 with the pinned dependencies. The source zip is excluded. The reader verifies the CSV digest. Download the original Kaggle zip separately if automatic access is unavailable. The scripts keep input records out of the exported results.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
sha256sum -c protocol.sha256
python replay.py /path/to/records.zip
python verify.py /path/to/records.zip
python coverage.py /path/to/records.zip
python followup.py /path/to/records.zip
python stress.py /path/to/records.zip
python compare.py /path/to/records.zip
python build.py
```

Omit the archive argument to download it automatically. replay.py writes replay-results.json. verify.py checks a fresh run against measured.json. coverage.py, followup.py and stress.py reproduce exploratory checks.

## Context


Mayo's [access management case](https://managementengineeringandconsulting.mayoclinic.org/event/right-patient-right-provider-right-time-advanced-analytics-for-capacity-management-1/) motivated the scheduling question. The [Platform monitoring overview](https://www.mayoclinicplatform.org/our-platform/optimization/) motivates tracking performance and missed groups. The access case comes from another team. This project is unaffiliated with either group. A [randomized study of targeted calls](https://pubmed.ncbi.nlm.nih.gov/27503436/) illustrates how additional reminders can be tested in practice.
