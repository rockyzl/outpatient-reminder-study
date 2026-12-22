# Who gets the 100 extra reminder calls each day?

[Open the V3.1 demo](https://rockyzl.github.io/outpatient-reminder-study/v3/) · [中文演示](https://rockyzl.github.io/outpatient-reminder-study/v3/#zh) · [Methods and controls](ORIGINAL.md)

**At 100 extra calls per day, I would test the past absence rate first.** On eight clinic dates it identified 329 later no-shows in 800 slots (41.1%). The updated model found 324, the original model 317 and the longest-wait list 219. The lead over the updated model was just five. All three attendance-based methods left out everyone without recorded history at this capacity.

The V3.1 demo compares four ways to order the same bookings. The single measure is **precision at the daily limit**. Divide the number of selected patient-days with a later no-show by the number selected, pooling the dates. This grades each list against observed attendance. No one was contacted and these counts cannot measure the benefit of a call.

## Four steps from a list to a decision

1. **Compare lists.** Replay 20,509 eligible patient-days from a [public Brazilian dataset](https://www.kaggle.com/datasets/joniarroba/noshowappointments). Switch between 50, 100 and 200 calls per day, inspect one date or reserve slots by group size. The leading rule, counts and percentages update together. At 100 per day the updated model beat the history rule on two dates, tied on two and trailed on four. Reserving slots under the history rule reached 341 previously unrepresented patient-days and changed the count of later misses from 329 to 296.
2. **See how each rule ranks three fictional patients.** The longest wait puts Alex first. The adjusted past absence rate and both model scores put Sam first. Each rule creates its own list.
3. **Explore what a call could change.** In a hypothetical example, 100 calls could avert two misses in the higher-risk group or 15 in the lower-risk group. Change the assumed effects to see when that choice reverses. The dataset cannot estimate those effects.
4. **Fill two confirmed openings.** In a fictional waitlist, one person can attend only in the morning and another can attend either time. Compare sequential offers with evaluating all feasible assignments. Both people have equal priority and each can take one opening. The example assumes compatible offers are accepted.

V3.1 changes the presentation and uses the same aggregate replay as [the earlier study](https://github.com/rockyzl/outpatient-reminder-study/tree/0cbdcffcd72f38b9bf0be4504b0dd971cf35ab4e). No additional appointments or outreach outcomes were collected. The simulations illustrate decisions and do not reproduce a clinic's scheduling system.

## How does the decision change?

At 50 calls per day the past absence rate ties the updated model. At 200 the original model leads. Requiring proportional access changes the result at 100 per day. Eight historical dates are insufficient for deployment.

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

## Research behind the examples

* A [randomized primary care trial](https://link.springer.com/article/10.1007/s11606-016-3813-0) found fewer no-shows with extra calls. The difference in arrivals was not significant. Count arrivals, early cancellations and refilled openings separately.
* A [two-hotel study](https://repositorio.iscte-iul.pt/bitstream/10071/18427/1/913-5943-1-PB.pdf) illustrates why staff-selected contacts and the full assigned groups can tell different stories. Include unanswered calls when evaluating an outreach trial.
* [Mayo Clinic Primary Care in Rochester and Kasson](https://communityhealth.mayoclinic.org/featured-stories/patient-portal-twoway-text) describes text offers for earlier openings. The two assignment algorithms in the demo are teaching examples.

## Run locally

To view the demo, open `index.html`. To rebuild and check the page from the included aggregates, run the following with Python 3. The optional interaction checks use Node.js 20 or newer.

```sh
python3 build.py
python3 check_results.py
npm install --no-save --package-lock=false jsdom@26.1.0
node test_demo.cjs
```

The tests check the English default, both language controls, 108 combinations of language, date, capacity and coverage rule, the call assumptions and all 16 availability combinations in each language. The root page and `v3/index.html` are identical for this release.

## Reproduce the underlying replay

Read [the original protocol](PROTOCOL.md) and [reproduction instructions](ORIGINAL.md). Use Python 3.12 and the pinned packages. Download the source zip separately or omit the path to request it from Kaggle. No source records, participant keys, account information or credentials are bundled.

```sh
python -m pip install -r requirements.txt
python compare.py /path/to/records.zip
python build.py
python check_results.py
```

Open index.html locally. The demo has no backend, tracking or remote script dependencies.
