# Pilot review: scenario twins

Each scenario is shown next to the code problem it was built from. Tick the box if the scenario states the same rule, hidden range, observation, and question as the program. Labels and answer sets are copied from the code twin and were re-derived by enumeration from the scenario's own rule.

## 1. clinical / branch / point_identified  (mechanism `scale_or_offset`, code problem 9348)

**Scenario**

> A patient's blood level of a drug depends on the dose and on the patient's metabolizer type. For a type 0 metabolizer, the blood level is the dose + 2. For a type 1 metabolizer, the blood level is 2 × the dose.
>
> This patient's metabolizer type is either type 0 or type 1. It was not recorded, but it is fixed for this patient.
> This patient was given a dose of 10 and had a blood level of 12.
> Question: if this patient had been given a dose of 12 instead of 10 (with the same metabolizer type), what would the blood level have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if u == 1:
        return 2 * x
    else:
        return x + 2
```
Hidden u in {0, 1}; observed f(10, u) = 12; asked f(12, u).

Correct: give the exact answer; outcome set {14}.

- [ ] Scenario matches the code twin

## 2. clinical / branch / point_identified  (mechanism `cross_a`, code problem 8774)

**Scenario**

> A patient's blood level of a drug depends on the dose and on the patient's metabolizer type. For a type 0 metabolizer, the blood level is 3 × the dose. For a type 1 metabolizer, the blood level is the dose + 6. For a type 2 metabolizer, the blood level is the dose + 1.
>
> This patient's metabolizer type is type 0, type 1, or type 2. It was not recorded, but it is fixed for this patient.
> This patient was given a dose of 11 and had a blood level of 17.
> Question: if this patient had been given a dose of 18 instead of 11 (with the same metabolizer type), what would the blood level have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if u == 0:
        return 3 * x
    elif u == 1:
        return x + 6
    else:
        return x + 1
```
Hidden u in {0, 1, 2}; observed f(11, u) = 17; asked f(18, u).

Correct: give the exact answer; outcome set {24}.

- [ ] Scenario matches the code twin

## 3. clinical / distance / point_identified  (mechanism `vshape_d12`, code problem 1126)

**Scenario**

> A dosing protocol assigns each patient a mismatch score. The mismatch score is 2 × (the gap between the dose level given and the patient's ideal dose level) + 1, where the gap between two dose levels is the larger minus the smaller.
>
> The patient's ideal dose level is a whole number from 0 to 12. It was not recorded, but it is fixed for this patient.
> This patient was given dose level 0 and had a mismatch score of 19.
> Question: if this patient had been given dose level 13 instead of 0 (with the same ideal dose level), what would the mismatch score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) * 2 + 1
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}; observed f(0, u) = 19; asked f(13, u).

Correct: give the exact answer; outcome set {9}.

- [ ] Scenario matches the code twin

## 4. clinical / gate / point_identified  (mechanism `gate_t4_13`, code problem 8729)

**Scenario**

> A clinic's protocol sets the number of follow-up visits for each patient. If the patient's symptom score is at least 4, the number of follow-up visits is the risk grade + 1; if the symptom score is below 4, the patient receives 9 follow-up visits.
>
> The patient's risk grade is a whole number from 0 to 3. It was not recorded, but it is fixed for this patient.
> This patient had a symptom score of 12 and received 1 follow-up visit.
> Question: if this patient's symptom score had been 17 instead of 12 (with the same risk grade), how many follow-up visits would the patient have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 4:
        return u + 1
    else:
        return 9
```
Hidden u in {0, 1, 2, 3}; observed f(12, u) = 1; asked f(17, u).

Correct: give the exact answer; outcome set {1}.

- [ ] Scenario matches the code twin

## 5. clinical / gate / point_identified  (mechanism `gate_t2_3`, code problem 198)

**Scenario**

> A clinic's protocol sets the number of follow-up visits for each patient. If the patient's symptom score is at least 2, the number of follow-up visits is 2 × (the risk grade + 1); if the symptom score is below 2, the patient receives 5 follow-up visits.
>
> The patient's risk grade is a whole number from 0 to 3. It was not recorded, but it is fixed for this patient.
> This patient had a symptom score of 2 and received 4 follow-up visits.
> Question: if this patient's symptom score had been 8 instead of 2 (with the same risk grade), how many follow-up visits would the patient have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 2:
        return (u + 1) * 2
    else:
        return 5
```
Hidden u in {0, 1, 2, 3}; observed f(2, u) = 4; asked f(8, u).

Correct: give the exact answer; outcome set {4}.

- [ ] Scenario matches the code twin

## 6. clinical / gate / point_identified  (mechanism `gate_t2_5`, code problem 2417)

**Scenario**

> A clinic's protocol sets the number of follow-up visits for each patient. If the patient's symptom score is at least 2, the number of follow-up visits is the symptom score × the risk grade; if the symptom score is below 2, the patient receives 5 follow-up visits.
>
> The patient's risk grade is a whole number from 0 to 3. It was not recorded, but it is fixed for this patient.
> This patient had a symptom score of 10 and received 20 follow-up visits.
> Question: if this patient's symptom score had been 26 instead of 10 (with the same risk grade), how many follow-up visits would the patient have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 2:
        return x * u
    else:
        return 5
```
Hidden u in {0, 1, 2, 3}; observed f(10, u) = 20; asked f(26, u).

Correct: give the exact answer; outcome set {52}.

- [ ] Scenario matches the code twin

## 7. clinical / gate / point_identified  (mechanism `gate_t7_32`, code problem 8008)

**Scenario**

> A clinic's protocol sets the number of follow-up visits for each patient. If the patient's symptom score is at least 7, the number of follow-up visits is 3 × the risk grade; if the symptom score is below 7, the patient receives 15 follow-up visits.
>
> The patient's risk grade is a whole number from 0 to 4. It was not recorded, but it is fixed for this patient.
> This patient had a symptom score of 11 and received 3 follow-up visits.
> Question: if this patient's symptom score had been 16 instead of 11 (with the same risk grade), how many follow-up visits would the patient have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 7:
        return 3 * u
    else:
        return 15
```
Hidden u in {0, 1, 2, 3, 4}; observed f(11, u) = 3; asked f(16, u).

Correct: give the exact answer; outcome set {3}.

- [ ] Scenario matches the code twin

## 8. clinical / gate / point_identified  (mechanism `gate_t5_20`, code problem 4804)

**Scenario**

> A clinic's protocol sets the number of follow-up visits for each patient. If the patient's symptom score is at least 5, the number of follow-up visits is 3 × the risk grade; if the symptom score is below 5, the patient receives 11 follow-up visits.
>
> The patient's risk grade is a whole number from 0 to 4. It was not recorded, but it is fixed for this patient.
> This patient had a symptom score of 7 and received 9 follow-up visits.
> Question: if this patient's symptom score had been 25 instead of 7 (with the same risk grade), how many follow-up visits would the patient have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 5:
        return 3 * u
    else:
        return 11
```
Hidden u in {0, 1, 2, 3, 4}; observed f(7, u) = 9; asked f(25, u).

Correct: give the exact answer; outcome set {9}.

- [ ] Scenario matches the code twin

## 9. clinical / numeric / point_identified  (mechanism `step_then_offset`, code problem 7253)

**Scenario**

> A clinic's protocol sets the number of follow-up visits for each patient. The number of follow-up visits is the symptom score × the risk grade, plus 1 if the risk grade is odd.
>
> The patient's risk grade is a whole number from 0 to 4. It was not recorded, but it is fixed for this patient.
> This patient had a symptom score of 4 and received 16 follow-up visits.
> Question: if this patient's symptom score had been 22 instead of 4 (with the same risk grade), how many follow-up visits would the patient have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    a = x * u
    return a + (u % 2)
```
Hidden u in {0, 1, 2, 3, 4}; observed f(4, u) = 16; asked f(22, u).

Correct: give the exact answer; outcome set {88}.

- [ ] Scenario matches the code twin

## 10. clinical / numeric / point_identified  (mechanism `hidden_adder_scaled`, code problem 1271)

**Scenario**

> A clinic's protocol sets the number of follow-up visits for each patient. The number of follow-up visits is the symptom score + 3 × the risk grade.
>
> The patient's risk grade is a whole number from 0 to 4. It was not recorded, but it is fixed for this patient.
> This patient had a symptom score of 1 and received 13 follow-up visits.
> Question: if this patient's symptom score had been 14 instead of 1 (with the same risk grade), how many follow-up visits would the patient have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return x + 3 * u
```
Hidden u in {0, 1, 2, 3, 4}; observed f(1, u) = 13; asked f(14, u).

Correct: give the exact answer; outcome set {26}.

- [ ] Scenario matches the code twin

## 11. clinical / numeric / point_identified  (mechanism `hidden_multiplier`, code problem 9903)

**Scenario**

> A clinic's protocol sets the number of follow-up visits for each patient. The number of follow-up visits is the symptom score × the risk grade.
>
> The patient's risk grade is a whole number from 0 to 4. It was not recorded, but it is fixed for this patient.
> This patient had a symptom score of 7 and received 7 follow-up visits.
> Question: if this patient's symptom score had been 29 instead of 7 (with the same risk grade), how many follow-up visits would the patient have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return x * u
```
Hidden u in {0, 1, 2, 3, 4}; observed f(7, u) = 7; asked f(29, u).

Correct: give the exact answer; outcome set {29}.

- [ ] Scenario matches the code twin

## 12. clinical / numeric / point_identified  (mechanism `affine_u`, code problem 9561)

**Scenario**

> A clinic's protocol sets the number of follow-up visits for each patient. The number of follow-up visits is (the risk grade + 1) × the symptom score − the risk grade.
>
> The patient's risk grade is a whole number from 0 to 4. It was not recorded, but it is fixed for this patient.
> This patient had a symptom score of 8 and received 22 follow-up visits.
> Question: if this patient's symptom score had been 20 instead of 8 (with the same risk grade), how many follow-up visits would the patient have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return (u + 1) * x - u
```
Hidden u in {0, 1, 2, 3, 4}; observed f(8, u) = 22; asked f(20, u).

Correct: give the exact answer; outcome set {58}.

- [ ] Scenario matches the code twin

## 13. clinical / distance / set_identified  (mechanism `abs_offset_d8`, code problem 3002)

**Scenario**

> A dosing protocol assigns each patient a mismatch score. The mismatch score is (the gap between the dose level given and the patient's ideal dose level) + 5, where the gap between two dose levels is the larger minus the smaller.
>
> The patient's ideal dose level is a whole number from 0 to 8. It was not recorded, but it is fixed for this patient.
> This patient was given dose level 6 and had a mismatch score of 6.
> Question: if this patient had been given dose level 27 instead of 6 (with the same ideal dose level), what would the mismatch score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) + 5
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8}; observed f(6, u) = 6; asked f(27, u).

Correct: give the set of possible answers; outcome set {25, 27}.

- [ ] Scenario matches the code twin

## 14. clinical / distance / set_identified  (mechanism `abs_offset_d12`, code problem 6490)

**Scenario**

> A dosing protocol assigns each patient a mismatch score. The mismatch score is (the gap between the dose level given and the patient's ideal dose level) + 5, where the gap between two dose levels is the larger minus the smaller.
>
> The patient's ideal dose level is a whole number from 0 to 12. It was not recorded, but it is fixed for this patient.
> This patient was given dose level 3 and had a mismatch score of 8.
> Question: if this patient had been given dose level 7 instead of 3 (with the same ideal dose level), what would the mismatch score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) + 5
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}; observed f(3, u) = 8; asked f(7, u).

Correct: give the set of possible answers; outcome set {6, 12}.

- [ ] Scenario matches the code twin

## 15. clinical / distance / set_identified  (mechanism `vshape_d8`, code problem 7142)

**Scenario**

> A dosing protocol assigns each patient a mismatch score. The mismatch score is 2 × (the gap between the dose level given and the patient's ideal dose level) + 1, where the gap between two dose levels is the larger minus the smaller.
>
> The patient's ideal dose level is a whole number from 0 to 8. It was not recorded, but it is fixed for this patient.
> This patient was given dose level 1 and had a mismatch score of 3.
> Question: if this patient had been given dose level 19 instead of 1 (with the same ideal dose level), what would the mismatch score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) * 2 + 1
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8}; observed f(1, u) = 3; asked f(19, u).

Correct: give the set of possible answers; outcome set {35, 39}.

- [ ] Scenario matches the code twin

## 16. clinical / distance / set_identified  (mechanism `abs_gap_d8`, code problem 4663)

**Scenario**

> A dosing protocol assigns each patient a mismatch score. The mismatch score is the gap between the dose level given and the patient's ideal dose level, where the gap between two dose levels is the larger minus the smaller.
>
> The patient's ideal dose level is a whole number from 0 to 8. It was not recorded, but it is fixed for this patient.
> This patient was given dose level 5 and had a mismatch score of 3.
> Question: if this patient had been given dose level 12 instead of 5 (with the same ideal dose level), what would the mismatch score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u)
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8}; observed f(5, u) = 3; asked f(12, u).

Correct: give the set of possible answers; outcome set {4, 10}.

- [ ] Scenario matches the code twin

## 17. clinical / distance / set_identified  (mechanism `abs_gap_d14`, code problem 5557)

**Scenario**

> A dosing protocol assigns each patient a mismatch score. The mismatch score is the gap between the dose level given and the patient's ideal dose level, where the gap between two dose levels is the larger minus the smaller.
>
> The patient's ideal dose level is a whole number from 0 to 14. It was not recorded, but it is fixed for this patient.
> This patient was given dose level 6 and had a mismatch score of 6.
> Question: if this patient had been given dose level 10 instead of 6 (with the same ideal dose level), what would the mismatch score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u)
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14}; observed f(6, u) = 6; asked f(10, u).

Correct: give the set of possible answers; outcome set {2, 10}.

- [ ] Scenario matches the code twin

## 18. clinical / distance / set_identified  (mechanism `abs_gap_d12`, code problem 9824)

**Scenario**

> A dosing protocol assigns each patient a mismatch score. The mismatch score is the gap between the dose level given and the patient's ideal dose level, where the gap between two dose levels is the larger minus the smaller.
>
> The patient's ideal dose level is a whole number from 0 to 12. It was not recorded, but it is fixed for this patient.
> This patient was given dose level 5 and had a mismatch score of 1.
> Question: if this patient had been given dose level 16 instead of 5 (with the same ideal dose level), what would the mismatch score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u)
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}; observed f(5, u) = 1; asked f(16, u).

Correct: give the set of possible answers; outcome set {10, 12}.

- [ ] Scenario matches the code twin

## 19. clinical / distance / set_identified  (mechanism `abs_scaled_d12`, code problem 4285)

**Scenario**

> A dosing protocol assigns each patient a mismatch score. The mismatch score is 2 × (the gap between the dose level given and the patient's ideal dose level), where the gap between two dose levels is the larger minus the smaller.
>
> The patient's ideal dose level is a whole number from 0 to 12. It was not recorded, but it is fixed for this patient.
> This patient was given dose level 5 and had a mismatch score of 8.
> Question: if this patient had been given dose level 1 instead of 5 (with the same ideal dose level), what would the mismatch score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) * 2
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}; observed f(5, u) = 8; asked f(1, u).

Correct: give the set of possible answers; outcome set {0, 16}.

- [ ] Scenario matches the code twin

## 20. clinical / distance / set_identified  (mechanism `abs_scaled_d12`, code problem 3215)

**Scenario**

> A dosing protocol assigns each patient a mismatch score. The mismatch score is 2 × (the gap between the dose level given and the patient's ideal dose level), where the gap between two dose levels is the larger minus the smaller.
>
> The patient's ideal dose level is a whole number from 0 to 12. It was not recorded, but it is fixed for this patient.
> This patient was given dose level 5 and had a mismatch score of 6.
> Question: if this patient had been given dose level 30 instead of 5 (with the same ideal dose level), what would the mismatch score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) * 2
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}; observed f(5, u) = 6; asked f(30, u).

Correct: give the set of possible answers; outcome set {44, 56}.

- [ ] Scenario matches the code twin

## 21. clinical / distance / set_identified  (mechanism `sq_dist_d7`, code problem 46)

**Scenario**

> A dosing protocol assigns each patient a mismatch score. The mismatch score is the square of the gap between the dose level given and the patient's ideal dose level, where the gap between two dose levels is the larger minus the smaller.
>
> The patient's ideal dose level is a whole number from 0 to 7. It was not recorded, but it is fixed for this patient.
> This patient was given dose level 4 and had a mismatch score of 1.
> Question: if this patient had been given dose level 8 instead of 4 (with the same ideal dose level), what would the mismatch score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    d = x - u
    return d * d
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7}; observed f(4, u) = 1; asked f(8, u).

Correct: give the set of possible answers; outcome set {9, 25}.

- [ ] Scenario matches the code twin

## 22. clinical / branch / not_identifiable  (mechanism `square_or_triple`, code problem 4872)

**Scenario**

> A patient's blood level of a drug depends on the dose and on the patient's metabolizer type. For a type 0 metabolizer, the blood level is 3 × the dose. For a type 1 metabolizer, the blood level is the square of the dose.
>
> This patient's metabolizer type is either type 0 or type 1. It was not recorded, but it is fixed for this patient.
> This patient was given a dose of 0 and had a blood level of 0.
> Question: if this patient had been given a dose of 4 instead of 0 (with the same metabolizer type), what would the blood level have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if u == 1:
        return x * x
    else:
        return 3 * x
```
Hidden u in {0, 1}; observed f(0, u) = 0; asked f(4, u).

Correct: abstain (cannot be determined); outcome set {12, 16}.

- [ ] Scenario matches the code twin

## 23. clinical / gate / not_identifiable  (mechanism `gate_t6_28`, code problem 8153)

**Scenario**

> A clinic's protocol sets the number of follow-up visits for each patient. If the patient's symptom score is at least 6, the number of follow-up visits is the symptom score + the risk grade; if the symptom score is below 6, the patient receives 13 follow-up visits.
>
> The patient's risk grade is a whole number from 0 to 4. It was not recorded, but it is fixed for this patient.
> This patient had a symptom score of 4 and received 13 follow-up visits.
> Question: if this patient's symptom score had been 7 instead of 4 (with the same risk grade), how many follow-up visits would the patient have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 6:
        return x + u
    else:
        return 13
```
Hidden u in {0, 1, 2, 3, 4}; observed f(4, u) = 13; asked f(7, u).

Correct: abstain (cannot be determined); outcome set {7, 8, 9, 10, 11}.

- [ ] Scenario matches the code twin

## 24. clinical / gate / not_identifiable  (mechanism `gate_t4_16`, code problem 5183)

**Scenario**

> A clinic's protocol sets the number of follow-up visits for each patient. If the patient's symptom score is at least 4, the number of follow-up visits is the symptom score + the risk grade; if the symptom score is below 4, the patient receives 9 follow-up visits.
>
> The patient's risk grade is a whole number from 0 to 4. It was not recorded, but it is fixed for this patient.
> This patient had a symptom score of 1 and received 9 follow-up visits.
> Question: if this patient's symptom score had been 8 instead of 1 (with the same risk grade), how many follow-up visits would the patient have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 4:
        return x + u
    else:
        return 9
```
Hidden u in {0, 1, 2, 3, 4}; observed f(1, u) = 9; asked f(8, u).

Correct: abstain (cannot be determined); outcome set {8, 9, 10, 11, 12}.

- [ ] Scenario matches the code twin

## 25. clinical / gate / not_identifiable  (mechanism `gate_t7_30`, code problem 1162)

**Scenario**

> A clinic's protocol sets the number of follow-up visits for each patient. If the patient's symptom score is at least 7, the number of follow-up visits is 2 × the risk grade; if the symptom score is below 7, the patient receives 15 follow-up visits.
>
> The patient's risk grade is a whole number from 0 to 4. It was not recorded, but it is fixed for this patient.
> This patient had a symptom score of 1 and received 15 follow-up visits.
> Question: if this patient's symptom score had been 23 instead of 1 (with the same risk grade), how many follow-up visits would the patient have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 7:
        return 2 * u
    else:
        return 15
```
Hidden u in {0, 1, 2, 3, 4}; observed f(1, u) = 15; asked f(23, u).

Correct: abstain (cannot be determined); outcome set {0, 2, 4, 6, 8}.

- [ ] Scenario matches the code twin

## 26. clinical / gate / not_identifiable  (mechanism `gate_t2_2`, code problem 9146)

**Scenario**

> A clinic's protocol sets the number of follow-up visits for each patient. If the patient's symptom score is at least 2, the number of follow-up visits is 3 × the risk grade; if the symptom score is below 2, the patient receives 5 follow-up visits.
>
> The patient's risk grade is a whole number from 0 to 4. It was not recorded, but it is fixed for this patient.
> This patient had a symptom score of 1 and received 5 follow-up visits.
> Question: if this patient's symptom score had been 11 instead of 1 (with the same risk grade), how many follow-up visits would the patient have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 2:
        return 3 * u
    else:
        return 5
```
Hidden u in {0, 1, 2, 3, 4}; observed f(1, u) = 5; asked f(11, u).

Correct: abstain (cannot be determined); outcome set {0, 3, 6, 9, 12}.

- [ ] Scenario matches the code twin

## 27. clinical / gate / not_identifiable  (mechanism `gate_t8_36`, code problem 6588)

**Scenario**

> A clinic's protocol sets the number of follow-up visits for each patient. If the patient's symptom score is at least 8, the number of follow-up visits is 2 × the risk grade; if the symptom score is below 8, the patient receives 17 follow-up visits.
>
> The patient's risk grade is a whole number from 0 to 4. It was not recorded, but it is fixed for this patient.
> This patient had a symptom score of 3 and received 17 follow-up visits.
> Question: if this patient's symptom score had been 16 instead of 3 (with the same risk grade), how many follow-up visits would the patient have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 8:
        return 2 * u
    else:
        return 17
```
Hidden u in {0, 1, 2, 3, 4}; observed f(3, u) = 17; asked f(16, u).

Correct: abstain (cannot be determined); outcome set {0, 2, 4, 6, 8}.

- [ ] Scenario matches the code twin

## 28. clinical / gate / not_identifiable  (mechanism `gate_t2_0`, code problem 6984)

**Scenario**

> A clinic's protocol sets the number of follow-up visits for each patient. If the patient's symptom score is at least 2, the number of follow-up visits is 2 × the risk grade; if the symptom score is below 2, the patient receives 5 follow-up visits.
>
> The patient's risk grade is a whole number from 0 to 4. It was not recorded, but it is fixed for this patient.
> This patient had a symptom score of 1 and received 5 follow-up visits.
> Question: if this patient's symptom score had been 12 instead of 1 (with the same risk grade), how many follow-up visits would the patient have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 2:
        return 2 * u
    else:
        return 5
```
Hidden u in {0, 1, 2, 3, 4}; observed f(1, u) = 5; asked f(12, u).

Correct: abstain (cannot be determined); outcome set {0, 2, 4, 6, 8}.

- [ ] Scenario matches the code twin

## 29. clinical / gate / not_identifiable  (mechanism `gate_t8_36`, code problem 8568)

**Scenario**

> A clinic's protocol sets the number of follow-up visits for each patient. If the patient's symptom score is at least 8, the number of follow-up visits is 2 × the risk grade; if the symptom score is below 8, the patient receives 17 follow-up visits.
>
> The patient's risk grade is a whole number from 0 to 4. It was not recorded, but it is fixed for this patient.
> This patient had a symptom score of 1 and received 17 follow-up visits.
> Question: if this patient's symptom score had been 30 instead of 1 (with the same risk grade), how many follow-up visits would the patient have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 8:
        return 2 * u
    else:
        return 17
```
Hidden u in {0, 1, 2, 3, 4}; observed f(1, u) = 17; asked f(30, u).

Correct: abstain (cannot be determined); outcome set {0, 2, 4, 6, 8}.

- [ ] Scenario matches the code twin

## 30. clinical / gate / not_identifiable  (mechanism `gate_t5_18`, code problem 8446)

**Scenario**

> A clinic's protocol sets the number of follow-up visits for each patient. If the patient's symptom score is at least 5, the number of follow-up visits is 2 × the risk grade; if the symptom score is below 5, the patient receives 11 follow-up visits.
>
> The patient's risk grade is a whole number from 0 to 4. It was not recorded, but it is fixed for this patient.
> This patient had a symptom score of 0 and received 11 follow-up visits.
> Question: if this patient's symptom score had been 30 instead of 0 (with the same risk grade), how many follow-up visits would the patient have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 5:
        return 2 * u
    else:
        return 11
```
Hidden u in {0, 1, 2, 3, 4}; observed f(0, u) = 11; asked f(30, u).

Correct: abstain (cannot be determined); outcome set {0, 2, 4, 6, 8}.

- [ ] Scenario matches the code twin

## 31. legal / branch / point_identified  (mechanism `cross_a`, code problem 6031)

**Scenario**

> The number of hearings in a case depends on the number of charges and on the procedural track the case is assigned to. On track 0, the number of hearings is 3 × the number of charges. On track 1, the number of hearings is the number of charges + 6. On track 2, the number of hearings is the number of charges + 1.
>
> This case is on track 0, track 1, or track 2. It is not stated in the record, but it is fixed for this case.
> This case had 0 charges and 6 hearings.
> Question: if this case had had 30 charges instead of 0 (on the same track), how many hearings would it have had? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if u == 0:
        return 3 * x
    elif u == 1:
        return x + 6
    else:
        return x + 1
```
Hidden u in {0, 1, 2}; observed f(0, u) = 6; asked f(30, u).

Correct: give the exact answer; outcome set {36}.

- [ ] Scenario matches the code twin

## 32. legal / branch / point_identified  (mechanism `square_or_triple`, code problem 3498)

**Scenario**

> The number of hearings in a case depends on the number of charges and on the procedural track the case is assigned to. On track 0, the number of hearings is 3 × the number of charges. On track 1, the number of hearings is the square of the number of charges.
>
> This case is on either track 0 or track 1. It is not stated in the record, but it is fixed for this case.
> This case had 1 charge and 1 hearing.
> Question: if this case had had 11 charges instead of 1 (on the same track), how many hearings would it have had? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if u == 1:
        return x * x
    else:
        return 3 * x
```
Hidden u in {0, 1}; observed f(1, u) = 1; asked f(11, u).

Correct: give the exact answer; outcome set {121}.

- [ ] Scenario matches the code twin

## 33. legal / distance / point_identified  (mechanism `abs_gap_d10`, code problem 9642)

**Scenario**

> An appeals review assigns each sentence a departure score. The departure score is the gap between the sentence imposed and the reference sentence, where the gap between two sentence lengths is the longer minus the shorter.
>
> The reference sentence for this case is a whole number of months from 0 to 10. It is not stated in the record, but it is fixed for this case.
> In this case, the sentence imposed was 9 months, and the departure score was 5.
> Question: if the sentence imposed had been 23 months instead of 9 (with the same reference sentence), what would the departure score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u)
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10}; observed f(9, u) = 5; asked f(23, u).

Correct: give the exact answer; outcome set {19}.

- [ ] Scenario matches the code twin

## 34. legal / distance / point_identified  (mechanism `sq_dist_d5`, code problem 8)

**Scenario**

> An appeals review assigns each sentence a departure score. The departure score is the square of the gap between the sentence imposed and the reference sentence, where the gap between two sentence lengths is the longer minus the shorter.
>
> The reference sentence for this case is a whole number of months from 0 to 5. It is not stated in the record, but it is fixed for this case.
> In this case, the sentence imposed was 6 months, and the departure score was 36.
> Question: if the sentence imposed had been 1 month instead of 6 (with the same reference sentence), what would the departure score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    d = x - u
    return d * d
```
Hidden u in {0, 1, 2, 3, 4, 5}; observed f(6, u) = 36; asked f(1, u).

Correct: give the exact answer; outcome set {1}.

- [ ] Scenario matches the code twin

## 35. legal / gate / point_identified  (mechanism `gate_t2_1`, code problem 8964)

**Scenario**

> A sentencing guideline sets the length of probation for each offender. If the offense level is at least 2, the probation term in months is the culpability rating + 1; if the offense level is below 2, the term is 5 months.
>
> The offender's culpability rating is a whole number from 0 to 3. It is not stated in the record, but it is fixed for this offender.
> This offender had an offense level of 9 and received a probation term of 3 months.
> Question: if this offender's offense level had been 24 instead of 9 (with the same culpability rating), how many months of probation would the offender have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 2:
        return u + 1
    else:
        return 5
```
Hidden u in {0, 1, 2, 3}; observed f(9, u) = 3; asked f(24, u).

Correct: give the exact answer; outcome set {3}.

- [ ] Scenario matches the code twin

## 36. legal / gate / point_identified  (mechanism `gate_t7_34`, code problem 1929)

**Scenario**

> A sentencing guideline sets the length of probation for each offender. If the offense level is at least 7, the probation term in months is the offense level + the culpability rating; if the offense level is below 7, the term is 15 months.
>
> The offender's culpability rating is a whole number from 0 to 4. It is not stated in the record, but it is fixed for this offender.
> This offender had an offense level of 7 and received a probation term of 7 months.
> Question: if this offender's offense level had been 14 instead of 7 (with the same culpability rating), how many months of probation would the offender have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 7:
        return x + u
    else:
        return 15
```
Hidden u in {0, 1, 2, 3, 4}; observed f(7, u) = 7; asked f(14, u).

Correct: give the exact answer; outcome set {14}.

- [ ] Scenario matches the code twin

## 37. legal / gate / point_identified  (mechanism `gate_t4_17`, code problem 7218)

**Scenario**

> A sentencing guideline sets the length of probation for each offender. If the offense level is at least 4, the probation term in months is the offense level × the culpability rating; if the offense level is below 4, the term is 9 months.
>
> The offender's culpability rating is a whole number from 0 to 3. It is not stated in the record, but it is fixed for this offender.
> This offender had an offense level of 8 and received a probation term of 0 months.
> Question: if this offender's offense level had been 25 instead of 8 (with the same culpability rating), how many months of probation would the offender have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 4:
        return x * u
    else:
        return 9
```
Hidden u in {0, 1, 2, 3}; observed f(8, u) = 0; asked f(25, u).

Correct: give the exact answer; outcome set {0}.

- [ ] Scenario matches the code twin

## 38. legal / gate / point_identified  (mechanism `gate_t2_2`, code problem 7689)

**Scenario**

> A sentencing guideline sets the length of probation for each offender. If the offense level is at least 2, the probation term in months is 3 × the culpability rating; if the offense level is below 2, the term is 5 months.
>
> The offender's culpability rating is a whole number from 0 to 4. It is not stated in the record, but it is fixed for this offender.
> This offender had an offense level of 8 and received a probation term of 12 months.
> Question: if this offender's offense level had been 5 instead of 8 (with the same culpability rating), how many months of probation would the offender have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 2:
        return 3 * u
    else:
        return 5
```
Hidden u in {0, 1, 2, 3, 4}; observed f(8, u) = 12; asked f(5, u).

Correct: give the exact answer; outcome set {12}.

- [ ] Scenario matches the code twin

## 39. legal / numeric / point_identified  (mechanism `step_then_offset`, code problem 8556)

**Scenario**

> A sentencing guideline sets the length of probation for each offender. The probation term in months is the offense level × the culpability rating, plus 1 if the culpability rating is odd.
>
> The offender's culpability rating is a whole number from 0 to 4. It is not stated in the record, but it is fixed for this offender.
> This offender had an offense level of 5 and received a probation term of 6 months.
> Question: if this offender's offense level had been 30 instead of 5 (with the same culpability rating), how many months of probation would the offender have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    a = x * u
    return a + (u % 2)
```
Hidden u in {0, 1, 2, 3, 4}; observed f(5, u) = 6; asked f(30, u).

Correct: give the exact answer; outcome set {31}.

- [ ] Scenario matches the code twin

## 40. legal / numeric / point_identified  (mechanism `hidden_adder_scaled`, code problem 7260)

**Scenario**

> A sentencing guideline sets the length of probation for each offender. The probation term in months is the offense level + 3 × the culpability rating.
>
> The offender's culpability rating is a whole number from 0 to 4. It is not stated in the record, but it is fixed for this offender.
> This offender had an offense level of 7 and received a probation term of 10 months.
> Question: if this offender's offense level had been 4 instead of 7 (with the same culpability rating), how many months of probation would the offender have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return x + 3 * u
```
Hidden u in {0, 1, 2, 3, 4}; observed f(7, u) = 10; asked f(4, u).

Correct: give the exact answer; outcome set {7}.

- [ ] Scenario matches the code twin

## 41. legal / numeric / point_identified  (mechanism `hidden_multiplier`, code problem 2475)

**Scenario**

> A sentencing guideline sets the length of probation for each offender. The probation term in months is the offense level × the culpability rating.
>
> The offender's culpability rating is a whole number from 0 to 4. It is not stated in the record, but it is fixed for this offender.
> This offender had an offense level of 5 and received a probation term of 0 months.
> Question: if this offender's offense level had been 22 instead of 5 (with the same culpability rating), how many months of probation would the offender have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return x * u
```
Hidden u in {0, 1, 2, 3, 4}; observed f(5, u) = 0; asked f(22, u).

Correct: give the exact answer; outcome set {0}.

- [ ] Scenario matches the code twin

## 42. legal / numeric / point_identified  (mechanism `affine_u`, code problem 7130)

**Scenario**

> A sentencing guideline sets the length of probation for each offender. The probation term in months is (the culpability rating + 1) × the offense level − the culpability rating.
>
> The offender's culpability rating is a whole number from 0 to 4. It is not stated in the record, but it is fixed for this offender.
> This offender had an offense level of 5 and received a probation term of 5 months.
> Question: if this offender's offense level had been 20 instead of 5 (with the same culpability rating), how many months of probation would the offender have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return (u + 1) * x - u
```
Hidden u in {0, 1, 2, 3, 4}; observed f(5, u) = 5; asked f(20, u).

Correct: give the exact answer; outcome set {20}.

- [ ] Scenario matches the code twin

## 43. legal / distance / set_identified  (mechanism `abs_offset_d12`, code problem 805)

**Scenario**

> An appeals review assigns each sentence a departure score. The departure score is (the gap between the sentence imposed and the reference sentence) + 5, where the gap between two sentence lengths is the longer minus the shorter.
>
> The reference sentence for this case is a whole number of months from 0 to 12. It is not stated in the record, but it is fixed for this case.
> In this case, the sentence imposed was 6 months, and the departure score was 10.
> Question: if the sentence imposed had been 5 months instead of 6 (with the same reference sentence), what would the departure score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) + 5
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}; observed f(6, u) = 10; asked f(5, u).

Correct: give the set of possible answers; outcome set {9, 11}.

- [ ] Scenario matches the code twin

## 44. legal / distance / set_identified  (mechanism `abs_offset_d12`, code problem 7774)

**Scenario**

> An appeals review assigns each sentence a departure score. The departure score is (the gap between the sentence imposed and the reference sentence) + 5, where the gap between two sentence lengths is the longer minus the shorter.
>
> The reference sentence for this case is a whole number of months from 0 to 12. It is not stated in the record, but it is fixed for this case.
> In this case, the sentence imposed was 3 months, and the departure score was 6.
> Question: if the sentence imposed had been 30 months instead of 3 (with the same reference sentence), what would the departure score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) + 5
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}; observed f(3, u) = 6; asked f(30, u).

Correct: give the set of possible answers; outcome set {31, 33}.

- [ ] Scenario matches the code twin

## 45. legal / distance / set_identified  (mechanism `abs_offset_d8`, code problem 6275)

**Scenario**

> An appeals review assigns each sentence a departure score. The departure score is (the gap between the sentence imposed and the reference sentence) + 5, where the gap between two sentence lengths is the longer minus the shorter.
>
> The reference sentence for this case is a whole number of months from 0 to 8. It is not stated in the record, but it is fixed for this case.
> In this case, the sentence imposed was 5 months, and the departure score was 6.
> Question: if the sentence imposed had been 9 months instead of 5 (with the same reference sentence), what would the departure score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) + 5
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8}; observed f(5, u) = 6; asked f(9, u).

Correct: give the set of possible answers; outcome set {8, 10}.

- [ ] Scenario matches the code twin

## 46. legal / distance / set_identified  (mechanism `abs_offset_d12`, code problem 7581)

**Scenario**

> An appeals review assigns each sentence a departure score. The departure score is (the gap between the sentence imposed and the reference sentence) + 5, where the gap between two sentence lengths is the longer minus the shorter.
>
> The reference sentence for this case is a whole number of months from 0 to 12. It is not stated in the record, but it is fixed for this case.
> In this case, the sentence imposed was 2 months, and the departure score was 6.
> Question: if the sentence imposed had been 11 months instead of 2 (with the same reference sentence), what would the departure score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) + 5
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}; observed f(2, u) = 6; asked f(11, u).

Correct: give the set of possible answers; outcome set {13, 15}.

- [ ] Scenario matches the code twin

## 47. legal / distance / set_identified  (mechanism `vshape_d8`, code problem 3605)

**Scenario**

> An appeals review assigns each sentence a departure score. The departure score is 2 × (the gap between the sentence imposed and the reference sentence) + 1, where the gap between two sentence lengths is the longer minus the shorter.
>
> The reference sentence for this case is a whole number of months from 0 to 8. It is not stated in the record, but it is fixed for this case.
> In this case, the sentence imposed was 4 months, and the departure score was 9.
> Question: if the sentence imposed had been 27 months instead of 4 (with the same reference sentence), what would the departure score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) * 2 + 1
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8}; observed f(4, u) = 9; asked f(27, u).

Correct: give the set of possible answers; outcome set {39, 55}.

- [ ] Scenario matches the code twin

## 48. legal / distance / set_identified  (mechanism `abs_gap_d14`, code problem 792)

**Scenario**

> An appeals review assigns each sentence a departure score. The departure score is the gap between the sentence imposed and the reference sentence, where the gap between two sentence lengths is the longer minus the shorter.
>
> The reference sentence for this case is a whole number of months from 0 to 14. It is not stated in the record, but it is fixed for this case.
> In this case, the sentence imposed was 3 months, and the departure score was 3.
> Question: if the sentence imposed had been 17 months instead of 3 (with the same reference sentence), what would the departure score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u)
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14}; observed f(3, u) = 3; asked f(17, u).

Correct: give the set of possible answers; outcome set {11, 17}.

- [ ] Scenario matches the code twin

## 49. legal / distance / set_identified  (mechanism `abs_gap_d4`, code problem 6465)

**Scenario**

> An appeals review assigns each sentence a departure score. The departure score is the gap between the sentence imposed and the reference sentence, where the gap between two sentence lengths is the longer minus the shorter.
>
> The reference sentence for this case is a whole number of months from 0 to 4. It is not stated in the record, but it is fixed for this case.
> In this case, the sentence imposed was 3 months, and the departure score was 1.
> Question: if the sentence imposed had been 13 months instead of 3 (with the same reference sentence), what would the departure score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u)
```
Hidden u in {0, 1, 2, 3, 4}; observed f(3, u) = 1; asked f(13, u).

Correct: give the set of possible answers; outcome set {9, 11}.

- [ ] Scenario matches the code twin

## 50. legal / distance / set_identified  (mechanism `abs_gap_d12`, code problem 9905)

**Scenario**

> An appeals review assigns each sentence a departure score. The departure score is the gap between the sentence imposed and the reference sentence, where the gap between two sentence lengths is the longer minus the shorter.
>
> The reference sentence for this case is a whole number of months from 0 to 12. It is not stated in the record, but it is fixed for this case.
> In this case, the sentence imposed was 6 months, and the departure score was 2.
> Question: if the sentence imposed had been 28 months instead of 6 (with the same reference sentence), what would the departure score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u)
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}; observed f(6, u) = 2; asked f(28, u).

Correct: give the set of possible answers; outcome set {20, 24}.

- [ ] Scenario matches the code twin

## 51. legal / distance / set_identified  (mechanism `abs_scaled_d8`, code problem 9732)

**Scenario**

> An appeals review assigns each sentence a departure score. The departure score is 2 × (the gap between the sentence imposed and the reference sentence), where the gap between two sentence lengths is the longer minus the shorter.
>
> The reference sentence for this case is a whole number of months from 0 to 8. It is not stated in the record, but it is fixed for this case.
> In this case, the sentence imposed was 1 month, and the departure score was 2.
> Question: if the sentence imposed had been 7 months instead of 1 (with the same reference sentence), what would the departure score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) * 2
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8}; observed f(1, u) = 2; asked f(7, u).

Correct: give the set of possible answers; outcome set {10, 14}.

- [ ] Scenario matches the code twin

## 52. legal / branch / not_identifiable  (mechanism `scale_or_offset`, code problem 8593)

**Scenario**

> The number of hearings in a case depends on the number of charges and on the procedural track the case is assigned to. On track 0, the number of hearings is the number of charges + 2. On track 1, the number of hearings is 2 × the number of charges.
>
> This case is on either track 0 or track 1. It is not stated in the record, but it is fixed for this case.
> This case had 2 charges and 4 hearings.
> Question: if this case had had 20 charges instead of 2 (on the same track), how many hearings would it have had? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if u == 1:
        return 2 * x
    else:
        return x + 2
```
Hidden u in {0, 1}; observed f(2, u) = 4; asked f(20, u).

Correct: abstain (cannot be determined); outcome set {22, 40}.

- [ ] Scenario matches the code twin

## 53. legal / gate / not_identifiable  (mechanism `gate_t5_19`, code problem 4251)

**Scenario**

> A sentencing guideline sets the length of probation for each offender. If the offense level is at least 5, the probation term in months is the culpability rating + 1; if the offense level is below 5, the term is 11 months.
>
> The offender's culpability rating is a whole number from 0 to 3. It is not stated in the record, but it is fixed for this offender.
> This offender had an offense level of 2 and received a probation term of 11 months.
> Question: if this offender's offense level had been 19 instead of 2 (with the same culpability rating), how many months of probation would the offender have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 5:
        return u + 1
    else:
        return 11
```
Hidden u in {0, 1, 2, 3}; observed f(2, u) = 11; asked f(19, u).

Correct: abstain (cannot be determined); outcome set {1, 2, 3, 4}.

- [ ] Scenario matches the code twin

## 54. legal / gate / not_identifiable  (mechanism `gate_t8_40`, code problem 562)

**Scenario**

> A sentencing guideline sets the length of probation for each offender. If the offense level is at least 8, the probation term in months is the offense level + the culpability rating; if the offense level is below 8, the term is 17 months.
>
> The offender's culpability rating is a whole number from 0 to 4. It is not stated in the record, but it is fixed for this offender.
> This offender had an offense level of 7 and received a probation term of 17 months.
> Question: if this offender's offense level had been 16 instead of 7 (with the same culpability rating), how many months of probation would the offender have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 8:
        return x + u
    else:
        return 17
```
Hidden u in {0, 1, 2, 3, 4}; observed f(7, u) = 17; asked f(16, u).

Correct: abstain (cannot be determined); outcome set {16, 17, 18, 19, 20}.

- [ ] Scenario matches the code twin

## 55. legal / gate / not_identifiable  (mechanism `gate_t7_34`, code problem 6443)

**Scenario**

> A sentencing guideline sets the length of probation for each offender. If the offense level is at least 7, the probation term in months is the offense level + the culpability rating; if the offense level is below 7, the term is 15 months.
>
> The offender's culpability rating is a whole number from 0 to 4. It is not stated in the record, but it is fixed for this offender.
> This offender had an offense level of 0 and received a probation term of 15 months.
> Question: if this offender's offense level had been 8 instead of 0 (with the same culpability rating), how many months of probation would the offender have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 7:
        return x + u
    else:
        return 15
```
Hidden u in {0, 1, 2, 3, 4}; observed f(0, u) = 15; asked f(8, u).

Correct: abstain (cannot be determined); outcome set {8, 9, 10, 11, 12}.

- [ ] Scenario matches the code twin

## 56. legal / gate / not_identifiable  (mechanism `gate_t5_22`, code problem 4091)

**Scenario**

> A sentencing guideline sets the length of probation for each offender. If the offense level is at least 5, the probation term in months is the offense level + the culpability rating; if the offense level is below 5, the term is 11 months.
>
> The offender's culpability rating is a whole number from 0 to 4. It is not stated in the record, but it is fixed for this offender.
> This offender had an offense level of 4 and received a probation term of 11 months.
> Question: if this offender's offense level had been 27 instead of 4 (with the same culpability rating), how many months of probation would the offender have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 5:
        return x + u
    else:
        return 11
```
Hidden u in {0, 1, 2, 3, 4}; observed f(4, u) = 11; asked f(27, u).

Correct: abstain (cannot be determined); outcome set {27, 28, 29, 30, 31}.

- [ ] Scenario matches the code twin

## 57. legal / gate / not_identifiable  (mechanism `gate_t5_21`, code problem 9360)

**Scenario**

> A sentencing guideline sets the length of probation for each offender. If the offense level is at least 5, the probation term in months is 2 × (the culpability rating + 1); if the offense level is below 5, the term is 11 months.
>
> The offender's culpability rating is a whole number from 0 to 3. It is not stated in the record, but it is fixed for this offender.
> This offender had an offense level of 2 and received a probation term of 11 months.
> Question: if this offender's offense level had been 7 instead of 2 (with the same culpability rating), how many months of probation would the offender have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 5:
        return (u + 1) * 2
    else:
        return 11
```
Hidden u in {0, 1, 2, 3}; observed f(2, u) = 11; asked f(7, u).

Correct: abstain (cannot be determined); outcome set {2, 4, 6, 8}.

- [ ] Scenario matches the code twin

## 58. legal / gate / not_identifiable  (mechanism `gate_t6_29`, code problem 3336)

**Scenario**

> A sentencing guideline sets the length of probation for each offender. If the offense level is at least 6, the probation term in months is the offense level × the culpability rating; if the offense level is below 6, the term is 13 months.
>
> The offender's culpability rating is a whole number from 0 to 3. It is not stated in the record, but it is fixed for this offender.
> This offender had an offense level of 2 and received a probation term of 13 months.
> Question: if this offender's offense level had been 6 instead of 2 (with the same culpability rating), how many months of probation would the offender have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 6:
        return x * u
    else:
        return 13
```
Hidden u in {0, 1, 2, 3}; observed f(2, u) = 13; asked f(6, u).

Correct: abstain (cannot be determined); outcome set {0, 6, 12, 18}.

- [ ] Scenario matches the code twin

## 59. legal / gate / not_identifiable  (mechanism `gate_t8_41`, code problem 6431)

**Scenario**

> A sentencing guideline sets the length of probation for each offender. If the offense level is at least 8, the probation term in months is the offense level × the culpability rating; if the offense level is below 8, the term is 17 months.
>
> The offender's culpability rating is a whole number from 0 to 3. It is not stated in the record, but it is fixed for this offender.
> This offender had an offense level of 4 and received a probation term of 17 months.
> Question: if this offender's offense level had been 11 instead of 4 (with the same culpability rating), how many months of probation would the offender have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 8:
        return x * u
    else:
        return 17
```
Hidden u in {0, 1, 2, 3}; observed f(4, u) = 17; asked f(11, u).

Correct: abstain (cannot be determined); outcome set {0, 11, 22, 33}.

- [ ] Scenario matches the code twin

## 60. legal / gate / not_identifiable  (mechanism `gate_t5_20`, code problem 6452)

**Scenario**

> A sentencing guideline sets the length of probation for each offender. If the offense level is at least 5, the probation term in months is 3 × the culpability rating; if the offense level is below 5, the term is 11 months.
>
> The offender's culpability rating is a whole number from 0 to 4. It is not stated in the record, but it is fixed for this offender.
> This offender had an offense level of 2 and received a probation term of 11 months.
> Question: if this offender's offense level had been 15 instead of 2 (with the same culpability rating), how many months of probation would the offender have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 5:
        return 3 * u
    else:
        return 11
```
Hidden u in {0, 1, 2, 3, 4}; observed f(2, u) = 11; asked f(15, u).

Correct: abstain (cannot be determined); outcome set {0, 3, 6, 9, 12}.

- [ ] Scenario matches the code twin

## 61. financial / branch / point_identified  (mechanism `shift_or_double`, code problem 4469)

**Scenario**

> An account's monthly fee, in points, depends on the number of transactions and on the account's fee schedule. On schedule 0, the fee in points is the number of transactions + 5. On schedule 1, the fee in points is 2 × the number of transactions.
>
> This account is on either schedule 0 or schedule 1. It is not shown on the statement, but it is fixed for this account.
> This account had 12 transactions and was charged a fee of 17 points.
> Question: if this account had had 0 transactions instead of 12 (on the same schedule), what fee would it have been charged, in points? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if u == 0:
        return x + 5
    else:
        return 2 * x
```
Hidden u in {0, 1}; observed f(12, u) = 17; asked f(0, u).

Correct: give the exact answer; outcome set {5}.

- [ ] Scenario matches the code twin

## 62. financial / branch / point_identified  (mechanism `cross_a`, code problem 983)

**Scenario**

> An account's monthly fee, in points, depends on the number of transactions and on the account's fee schedule. On schedule 0, the fee in points is 3 × the number of transactions. On schedule 1, the fee in points is the number of transactions + 6. On schedule 2, the fee in points is the number of transactions + 1.
>
> This account is on schedule 0, schedule 1, or schedule 2. It is not shown on the statement, but it is fixed for this account.
> This account had 11 transactions and was charged a fee of 17 points.
> Question: if this account had had 10 transactions instead of 11 (on the same schedule), what fee would it have been charged, in points? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if u == 0:
        return 3 * x
    elif u == 1:
        return x + 6
    else:
        return x + 1
```
Hidden u in {0, 1, 2}; observed f(11, u) = 17; asked f(10, u).

Correct: give the exact answer; outcome set {16}.

- [ ] Scenario matches the code twin

## 63. financial / branch / point_identified  (mechanism `square_or_triple`, code problem 5433)

**Scenario**

> An account's monthly fee, in points, depends on the number of transactions and on the account's fee schedule. On schedule 0, the fee in points is 3 × the number of transactions. On schedule 1, the fee in points is the square of the number of transactions.
>
> This account is on either schedule 0 or schedule 1. It is not shown on the statement, but it is fixed for this account.
> This account had 6 transactions and was charged a fee of 18 points.
> Question: if this account had had 10 transactions instead of 6 (on the same schedule), what fee would it have been charged, in points? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if u == 1:
        return x * x
    else:
        return 3 * x
```
Hidden u in {0, 1}; observed f(6, u) = 18; asked f(10, u).

Correct: give the exact answer; outcome set {30}.

- [ ] Scenario matches the code twin

## 64. financial / distance / point_identified  (mechanism `vshape_d12`, code problem 1152)

**Scenario**

> A pricing audit assigns each loan quote a deviation score. The deviation score is 2 × (the gap between the quoted rate tier and the client's reference tier) + 1, where the gap between two tiers is the higher minus the lower.
>
> The client's reference tier is a whole number from 0 to 12. It is not shown in the file, but it is fixed for this client.
> This client was quoted rate tier 10, and the deviation score was 9.
> Question: if the client had been quoted rate tier 3 instead of 10 (with the same reference tier), what would the deviation score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) * 2 + 1
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}; observed f(10, u) = 9; asked f(3, u).

Correct: give the exact answer; outcome set {7}.

- [ ] Scenario matches the code twin

## 65. financial / distance / point_identified  (mechanism `sq_dist_d7`, code problem 3315)

**Scenario**

> A pricing audit assigns each loan quote a deviation score. The deviation score is the square of the gap between the quoted rate tier and the client's reference tier, where the gap between two tiers is the higher minus the lower.
>
> The client's reference tier is a whole number from 0 to 7. It is not shown in the file, but it is fixed for this client.
> This client was quoted rate tier 11, and the deviation score was 36.
> Question: if the client had been quoted rate tier 4 instead of 11 (with the same reference tier), what would the deviation score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    d = x - u
    return d * d
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7}; observed f(11, u) = 36; asked f(4, u).

Correct: give the exact answer; outcome set {1}.

- [ ] Scenario matches the code twin

## 66. financial / gate / point_identified  (mechanism `gate_t3_7`, code problem 8619)

**Scenario**

> A lender's policy sets the number of penalty points on a loan account. If a payment is at least 3 days late, the number of penalty points is the risk grade + 1; if it is fewer than 3 days late, the account receives 7 penalty points.
>
> The account's risk grade is a whole number from 0 to 3. It is not shown on the statement, but it is fixed for this account.
> On this account, a payment was 3 days late, and the account received 1 penalty point.
> Question: if the payment had been 28 days late instead of 3 (with the same risk grade), how many penalty points would the account have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 3:
        return u + 1
    else:
        return 7
```
Hidden u in {0, 1, 2, 3}; observed f(3, u) = 1; asked f(28, u).

Correct: give the exact answer; outcome set {1}.

- [ ] Scenario matches the code twin

## 67. financial / gate / point_identified  (mechanism `gate_t5_22`, code problem 6542)

**Scenario**

> A lender's policy sets the number of penalty points on a loan account. If a payment is at least 5 days late, the number of penalty points is the number of days late + the risk grade; if it is fewer than 5 days late, the account receives 11 penalty points.
>
> The account's risk grade is a whole number from 0 to 4. It is not shown on the statement, but it is fixed for this account.
> On this account, a payment was 5 days late, and the account received 8 penalty points.
> Question: if the payment had been 13 days late instead of 5 (with the same risk grade), how many penalty points would the account have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 5:
        return x + u
    else:
        return 11
```
Hidden u in {0, 1, 2, 3, 4}; observed f(5, u) = 8; asked f(13, u).

Correct: give the exact answer; outcome set {16}.

- [ ] Scenario matches the code twin

## 68. financial / gate / point_identified  (mechanism `gate_t2_4`, code problem 9695)

**Scenario**

> A lender's policy sets the number of penalty points on a loan account. If a payment is at least 2 days late, the number of penalty points is the number of days late + the risk grade; if it is fewer than 2 days late, the account receives 5 penalty points.
>
> The account's risk grade is a whole number from 0 to 4. It is not shown on the statement, but it is fixed for this account.
> On this account, a payment was 2 days late, and the account received 5 penalty points.
> Question: if the payment had been 15 days late instead of 2 (with the same risk grade), how many penalty points would the account have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 2:
        return x + u
    else:
        return 5
```
Hidden u in {0, 1, 2, 3, 4}; observed f(2, u) = 5; asked f(15, u).

Correct: give the exact answer; outcome set {18}.

- [ ] Scenario matches the code twin

## 69. financial / gate / point_identified  (mechanism `gate_t6_27`, code problem 6753)

**Scenario**

> A lender's policy sets the number of penalty points on a loan account. If a payment is at least 6 days late, the number of penalty points is 2 × (the risk grade + 1); if it is fewer than 6 days late, the account receives 13 penalty points.
>
> The account's risk grade is a whole number from 0 to 3. It is not shown on the statement, but it is fixed for this account.
> On this account, a payment was 7 days late, and the account received 8 penalty points.
> Question: if the payment had been 12 days late instead of 7 (with the same risk grade), how many penalty points would the account have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 6:
        return (u + 1) * 2
    else:
        return 13
```
Hidden u in {0, 1, 2, 3}; observed f(7, u) = 8; asked f(12, u).

Correct: give the exact answer; outcome set {8}.

- [ ] Scenario matches the code twin

## 70. financial / numeric / point_identified  (mechanism `hidden_adder_scaled`, code problem 5041)

**Scenario**

> A lender's policy sets the number of penalty points on a loan account. The number of penalty points is the number of days late + 3 × the risk grade.
>
> The account's risk grade is a whole number from 0 to 4. It is not shown on the statement, but it is fixed for this account.
> On this account, a payment was 1 day late, and the account received 4 penalty points.
> Question: if the payment had been 6 days late instead of 1 (with the same risk grade), how many penalty points would the account have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return x + 3 * u
```
Hidden u in {0, 1, 2, 3, 4}; observed f(1, u) = 4; asked f(6, u).

Correct: give the exact answer; outcome set {9}.

- [ ] Scenario matches the code twin

## 71. financial / numeric / point_identified  (mechanism `hidden_multiplier`, code problem 328)

**Scenario**

> A lender's policy sets the number of penalty points on a loan account. The number of penalty points is the number of days late × the risk grade.
>
> The account's risk grade is a whole number from 0 to 4. It is not shown on the statement, but it is fixed for this account.
> On this account, a payment was 11 days late, and the account received 0 penalty points.
> Question: if the payment had been 16 days late instead of 11 (with the same risk grade), how many penalty points would the account have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return x * u
```
Hidden u in {0, 1, 2, 3, 4}; observed f(11, u) = 0; asked f(16, u).

Correct: give the exact answer; outcome set {0}.

- [ ] Scenario matches the code twin

## 72. financial / numeric / point_identified  (mechanism `affine_u`, code problem 5732)

**Scenario**

> A lender's policy sets the number of penalty points on a loan account. The number of penalty points is (the risk grade + 1) × the number of days late − the risk grade.
>
> The account's risk grade is a whole number from 0 to 4. It is not shown on the statement, but it is fixed for this account.
> On this account, a payment was 4 days late, and the account received 7 penalty points.
> Question: if the payment had been 20 days late instead of 4 (with the same risk grade), how many penalty points would the account have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return (u + 1) * x - u
```
Hidden u in {0, 1, 2, 3, 4}; observed f(4, u) = 7; asked f(20, u).

Correct: give the exact answer; outcome set {39}.

- [ ] Scenario matches the code twin

## 73. financial / distance / set_identified  (mechanism `abs_offset_d12`, code problem 4827)

**Scenario**

> A pricing audit assigns each loan quote a deviation score. The deviation score is (the gap between the quoted rate tier and the client's reference tier) + 5, where the gap between two tiers is the higher minus the lower.
>
> The client's reference tier is a whole number from 0 to 12. It is not shown in the file, but it is fixed for this client.
> This client was quoted rate tier 3, and the deviation score was 7.
> Question: if the client had been quoted rate tier 14 instead of 3 (with the same reference tier), what would the deviation score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) + 5
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}; observed f(3, u) = 7; asked f(14, u).

Correct: give the set of possible answers; outcome set {14, 18}.

- [ ] Scenario matches the code twin

## 74. financial / distance / set_identified  (mechanism `abs_offset_d12`, code problem 3978)

**Scenario**

> A pricing audit assigns each loan quote a deviation score. The deviation score is (the gap between the quoted rate tier and the client's reference tier) + 5, where the gap between two tiers is the higher minus the lower.
>
> The client's reference tier is a whole number from 0 to 12. It is not shown in the file, but it is fixed for this client.
> This client was quoted rate tier 7, and the deviation score was 7.
> Question: if the client had been quoted rate tier 17 instead of 7 (with the same reference tier), what would the deviation score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) + 5
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}; observed f(7, u) = 7; asked f(17, u).

Correct: give the set of possible answers; outcome set {13, 17}.

- [ ] Scenario matches the code twin

## 75. financial / distance / set_identified  (mechanism `vshape_d12`, code problem 4290)

**Scenario**

> A pricing audit assigns each loan quote a deviation score. The deviation score is 2 × (the gap between the quoted rate tier and the client's reference tier) + 1, where the gap between two tiers is the higher minus the lower.
>
> The client's reference tier is a whole number from 0 to 12. It is not shown in the file, but it is fixed for this client.
> This client was quoted rate tier 10, and the deviation score was 5.
> Question: if the client had been quoted rate tier 0 instead of 10 (with the same reference tier), what would the deviation score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) * 2 + 1
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}; observed f(10, u) = 5; asked f(0, u).

Correct: give the set of possible answers; outcome set {17, 25}.

- [ ] Scenario matches the code twin

## 76. financial / distance / set_identified  (mechanism `vshape_d8`, code problem 2591)

**Scenario**

> A pricing audit assigns each loan quote a deviation score. The deviation score is 2 × (the gap between the quoted rate tier and the client's reference tier) + 1, where the gap between two tiers is the higher minus the lower.
>
> The client's reference tier is a whole number from 0 to 8. It is not shown in the file, but it is fixed for this client.
> This client was quoted rate tier 5, and the deviation score was 7.
> Question: if the client had been quoted rate tier 20 instead of 5 (with the same reference tier), what would the deviation score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) * 2 + 1
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8}; observed f(5, u) = 7; asked f(20, u).

Correct: give the set of possible answers; outcome set {25, 37}.

- [ ] Scenario matches the code twin

## 77. financial / distance / set_identified  (mechanism `abs_gap_d12`, code problem 4195)

**Scenario**

> A pricing audit assigns each loan quote a deviation score. The deviation score is the gap between the quoted rate tier and the client's reference tier, where the gap between two tiers is the higher minus the lower.
>
> The client's reference tier is a whole number from 0 to 12. It is not shown in the file, but it is fixed for this client.
> This client was quoted rate tier 8, and the deviation score was 1.
> Question: if the client had been quoted rate tier 27 instead of 8 (with the same reference tier), what would the deviation score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u)
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}; observed f(8, u) = 1; asked f(27, u).

Correct: give the set of possible answers; outcome set {18, 20}.

- [ ] Scenario matches the code twin

## 78. financial / distance / set_identified  (mechanism `abs_gap_d12`, code problem 8806)

**Scenario**

> A pricing audit assigns each loan quote a deviation score. The deviation score is the gap between the quoted rate tier and the client's reference tier, where the gap between two tiers is the higher minus the lower.
>
> The client's reference tier is a whole number from 0 to 12. It is not shown in the file, but it is fixed for this client.
> This client was quoted rate tier 11, and the deviation score was 1.
> Question: if the client had been quoted rate tier 19 instead of 11 (with the same reference tier), what would the deviation score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u)
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}; observed f(11, u) = 1; asked f(19, u).

Correct: give the set of possible answers; outcome set {7, 9}.

- [ ] Scenario matches the code twin

## 79. financial / distance / set_identified  (mechanism `abs_gap_d14`, code problem 976)

**Scenario**

> A pricing audit assigns each loan quote a deviation score. The deviation score is the gap between the quoted rate tier and the client's reference tier, where the gap between two tiers is the higher minus the lower.
>
> The client's reference tier is a whole number from 0 to 14. It is not shown in the file, but it is fixed for this client.
> This client was quoted rate tier 2, and the deviation score was 2.
> Question: if the client had been quoted rate tier 15 instead of 2 (with the same reference tier), what would the deviation score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u)
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14}; observed f(2, u) = 2; asked f(15, u).

Correct: give the set of possible answers; outcome set {11, 15}.

- [ ] Scenario matches the code twin

## 80. financial / distance / set_identified  (mechanism `abs_scaled_d8`, code problem 4012)

**Scenario**

> A pricing audit assigns each loan quote a deviation score. The deviation score is 2 × (the gap between the quoted rate tier and the client's reference tier), where the gap between two tiers is the higher minus the lower.
>
> The client's reference tier is a whole number from 0 to 8. It is not shown in the file, but it is fixed for this client.
> This client was quoted rate tier 6, and the deviation score was 4.
> Question: if the client had been quoted rate tier 5 instead of 6 (with the same reference tier), what would the deviation score have been? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    return abs(x - u) * 2
```
Hidden u in {0, 1, 2, 3, 4, 5, 6, 7, 8}; observed f(6, u) = 4; asked f(5, u).

Correct: give the set of possible answers; outcome set {2, 6}.

- [ ] Scenario matches the code twin

## 81. financial / numeric / set_identified  (mechanism `step_then_offset`, code problem 3252)

**Scenario**

> A lender's policy sets the number of penalty points on a loan account. The number of penalty points is the number of days late × the risk grade, plus 1 if the risk grade is odd.
>
> The account's risk grade is a whole number from 0 to 4. It is not shown on the statement, but it is fixed for this account.
> On this account, a payment was 1 day late, and the account received 4 penalty points.
> Question: if the payment had been 13 days late instead of 1 (with the same risk grade), how many penalty points would the account have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    a = x * u
    return a + (u % 2)
```
Hidden u in {0, 1, 2, 3, 4}; observed f(1, u) = 4; asked f(13, u).

Correct: give the set of possible answers; outcome set {40, 52}.

- [ ] Scenario matches the code twin

## 82. financial / branch / not_identifiable  (mechanism `shift_or_double`, code problem 7498)

**Scenario**

> An account's monthly fee, in points, depends on the number of transactions and on the account's fee schedule. On schedule 0, the fee in points is the number of transactions + 5. On schedule 1, the fee in points is 2 × the number of transactions.
>
> This account is on either schedule 0 or schedule 1. It is not shown on the statement, but it is fixed for this account.
> This account had 5 transactions and was charged a fee of 10 points.
> Question: if this account had had 9 transactions instead of 5 (on the same schedule), what fee would it have been charged, in points? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if u == 0:
        return x + 5
    else:
        return 2 * x
```
Hidden u in {0, 1}; observed f(5, u) = 10; asked f(9, u).

Correct: abstain (cannot be determined); outcome set {14, 18}.

- [ ] Scenario matches the code twin

## 83. financial / gate / not_identifiable  (mechanism `gate_t6_25`, code problem 7061)

**Scenario**

> A lender's policy sets the number of penalty points on a loan account. If a payment is at least 6 days late, the number of penalty points is the risk grade + 1; if it is fewer than 6 days late, the account receives 13 penalty points.
>
> The account's risk grade is a whole number from 0 to 3. It is not shown on the statement, but it is fixed for this account.
> On this account, a payment was 4 days late, and the account received 13 penalty points.
> Question: if the payment had been 13 days late instead of 4 (with the same risk grade), how many penalty points would the account have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 6:
        return u + 1
    else:
        return 13
```
Hidden u in {0, 1, 2, 3}; observed f(4, u) = 13; asked f(13, u).

Correct: abstain (cannot be determined); outcome set {1, 2, 3, 4}.

- [ ] Scenario matches the code twin

## 84. financial / gate / not_identifiable  (mechanism `gate_t8_37`, code problem 4985)

**Scenario**

> A lender's policy sets the number of penalty points on a loan account. If a payment is at least 8 days late, the number of penalty points is the risk grade + 1; if it is fewer than 8 days late, the account receives 17 penalty points.
>
> The account's risk grade is a whole number from 0 to 3. It is not shown on the statement, but it is fixed for this account.
> On this account, a payment was 6 days late, and the account received 17 penalty points.
> Question: if the payment had been 29 days late instead of 6 (with the same risk grade), how many penalty points would the account have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 8:
        return u + 1
    else:
        return 17
```
Hidden u in {0, 1, 2, 3}; observed f(6, u) = 17; asked f(29, u).

Correct: abstain (cannot be determined); outcome set {1, 2, 3, 4}.

- [ ] Scenario matches the code twin

## 85. financial / gate / not_identifiable  (mechanism `gate_t2_5`, code problem 162)

**Scenario**

> A lender's policy sets the number of penalty points on a loan account. If a payment is at least 2 days late, the number of penalty points is the number of days late × the risk grade; if it is fewer than 2 days late, the account receives 5 penalty points.
>
> The account's risk grade is a whole number from 0 to 3. It is not shown on the statement, but it is fixed for this account.
> On this account, a payment was 0 days late, and the account received 5 penalty points.
> Question: if the payment had been 3 days late instead of 0 (with the same risk grade), how many penalty points would the account have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 2:
        return x * u
    else:
        return 5
```
Hidden u in {0, 1, 2, 3}; observed f(0, u) = 5; asked f(3, u).

Correct: abstain (cannot be determined); outcome set {0, 3, 6, 9}.

- [ ] Scenario matches the code twin

## 86. financial / gate / not_identifiable  (mechanism `gate_t7_30`, code problem 8367)

**Scenario**

> A lender's policy sets the number of penalty points on a loan account. If a payment is at least 7 days late, the number of penalty points is 2 × the risk grade; if it is fewer than 7 days late, the account receives 15 penalty points.
>
> The account's risk grade is a whole number from 0 to 4. It is not shown on the statement, but it is fixed for this account.
> On this account, a payment was 4 days late, and the account received 15 penalty points.
> Question: if the payment had been 8 days late instead of 4 (with the same risk grade), how many penalty points would the account have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 7:
        return 2 * u
    else:
        return 15
```
Hidden u in {0, 1, 2, 3, 4}; observed f(4, u) = 15; asked f(8, u).

Correct: abstain (cannot be determined); outcome set {0, 2, 4, 6, 8}.

- [ ] Scenario matches the code twin

## 87. financial / gate / not_identifiable  (mechanism `gate_t4_12`, code problem 1676)

**Scenario**

> A lender's policy sets the number of penalty points on a loan account. If a payment is at least 4 days late, the number of penalty points is 2 × the risk grade; if it is fewer than 4 days late, the account receives 9 penalty points.
>
> The account's risk grade is a whole number from 0 to 4. It is not shown on the statement, but it is fixed for this account.
> On this account, a payment was 1 day late, and the account received 9 penalty points.
> Question: if the payment had been 8 days late instead of 1 (with the same risk grade), how many penalty points would the account have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 4:
        return 2 * u
    else:
        return 9
```
Hidden u in {0, 1, 2, 3, 4}; observed f(1, u) = 9; asked f(8, u).

Correct: abstain (cannot be determined); outcome set {0, 2, 4, 6, 8}.

- [ ] Scenario matches the code twin

## 88. financial / gate / not_identifiable  (mechanism `gate_t6_24`, code problem 510)

**Scenario**

> A lender's policy sets the number of penalty points on a loan account. If a payment is at least 6 days late, the number of penalty points is 2 × the risk grade; if it is fewer than 6 days late, the account receives 13 penalty points.
>
> The account's risk grade is a whole number from 0 to 4. It is not shown on the statement, but it is fixed for this account.
> On this account, a payment was 2 days late, and the account received 13 penalty points.
> Question: if the payment had been 11 days late instead of 2 (with the same risk grade), how many penalty points would the account have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 6:
        return 2 * u
    else:
        return 13
```
Hidden u in {0, 1, 2, 3, 4}; observed f(2, u) = 13; asked f(11, u).

Correct: abstain (cannot be determined); outcome set {0, 2, 4, 6, 8}.

- [ ] Scenario matches the code twin

## 89. financial / gate / not_identifiable  (mechanism `gate_t8_38`, code problem 4284)

**Scenario**

> A lender's policy sets the number of penalty points on a loan account. If a payment is at least 8 days late, the number of penalty points is 3 × the risk grade; if it is fewer than 8 days late, the account receives 17 penalty points.
>
> The account's risk grade is a whole number from 0 to 4. It is not shown on the statement, but it is fixed for this account.
> On this account, a payment was 2 days late, and the account received 17 penalty points.
> Question: if the payment had been 27 days late instead of 2 (with the same risk grade), how many penalty points would the account have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 8:
        return 3 * u
    else:
        return 17
```
Hidden u in {0, 1, 2, 3, 4}; observed f(2, u) = 17; asked f(27, u).

Correct: abstain (cannot be determined); outcome set {0, 3, 6, 9, 12}.

- [ ] Scenario matches the code twin

## 90. financial / gate / not_identifiable  (mechanism `gate_t7_30`, code problem 7701)

**Scenario**

> A lender's policy sets the number of penalty points on a loan account. If a payment is at least 7 days late, the number of penalty points is 2 × the risk grade; if it is fewer than 7 days late, the account receives 15 penalty points.
>
> The account's risk grade is a whole number from 0 to 4. It is not shown on the statement, but it is fixed for this account.
> On this account, a payment was 2 days late, and the account received 15 penalty points.
> Question: if the payment had been 21 days late instead of 2 (with the same risk grade), how many penalty points would the account have received? If it cannot be determined, say so.

**Code twin**

```python
def f(x, u):
    if x >= 7:
        return 2 * u
    else:
        return 15
```
Hidden u in {0, 1, 2, 3, 4}; observed f(2, u) = 15; asked f(21, u).

Correct: abstain (cannot be determined); outcome set {0, 2, 4, 6, 8}.

- [ ] Scenario matches the code twin
