# T7 - B?o c?o ??nh gi? ??c l?p tr?n t?p Test BGL

## 1. Th?ng tin chung

| H?ng m?c | N?i dung |
|---|---|
| ?? t?i | N3.10 - Ph?t hi?n b?t th??ng trong log v? d? li?u v?n h?nh m?ng |
| ??n v? | UTH - VNPT NET |
| C?ng vi?c | T7 / Issue #55 |
| Ng??i th?c hi?n | L? Duy Khang |
| Vai tr? | Independent Tester |
| Ng?y th?c hi?n | 26/12/2026 |
| Freeze tag | bgl-freeze-v1.0 |
| Freeze commit | ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6 |
| Branch | feat/t7-bgl-frozen-evaluation |
| Tr?ng th?i | TECHNICAL PASS - Ch? reviewer nghi?m thu |

## 2. M?c ti?u v? ph?m vi

??nh gi? ??c l?p to?n b? BGL b?ng Evaluation Framework
ch?nh th?c v?i Rule_FATAL, Baseline_ZScore v? Isolation_Forest.

Kh?ng s? d?ng h??ng MVP t?i PR #127.
Kh?ng s?a detector, threshold ho?c c?u h?nh ?? ??ng b?ng.
Kh?ng s? d?ng Test ?? l?a ch?n si?u tham s?.

## 3. M?i tr??ng th?c thi

| Th?nh ph?n | Phi?n b?n |
| --- | --- |
| Python | 3.11.9 |
| pandas | 2.2.3 |
| numpy | 2.4.6 |
| pyarrow | 27.0.0 |
| scikit-learn | 1.9.1 |
| PyYAML | 6.0.3 |

H? ?i?u h?nh: Windows. Shell: PowerShell.
Pip check: kh?ng ph?t hi?n dependency b? l?i.

## 4. D? li?u ??u v?o

| Ch? ti?u | Gi? tr? |
|---|---:|
| T?ng s? c?a s? BGL | 61.841 |
| ?? d?i c?a s? | 300 gi?y |
| T?ng s? c?t | 26 |
| ??c tr?ng B? A | 20 |
| Normal windows | 60.787 |
| Anomaly windows | 1.054 |
| Episodes | 730 |
| T?ng s? d?ng log b?t th??ng | 348.460 |
| Timestamp tr?ng l?p | 0 |
| Data Contract | 15/15 PASS |

### 4.1. SHA-256 c?u h?nh v? d? li?u

| T?p | SHA-256 |
| --- | --- |
| config/detection.yaml | 09737c1d351f35aa0c400c394f82a0d6722ce7df71977f87b88928b990fa7047 |
| config/experiment.yaml | 629030e5989df85d22185dd9a9b70e4c12ad7d0d2d220013a8cb716e070902af |
| config/severity_rules.yaml | b4f24c12088ba3ed945a82d5566111c90cadfd39153cfbf992f0670a795036b9 |
| config/drain3.ini | d46fed01bc3aea6a052b9bf5ff796aa7e6dab8d9033e70f7f0a90db4d41a0964 |
| data/features/bgl_windows_A.parquet | 07a281ae0e9c0957cc79cb9c18e7dca735a3a554e99fc43bd4545f4af8d7af56 |
| data/processed/bgl_episodes.csv | 102eb527582b38d824128b059cc529f874d5139e94e12bacb3c3918e42f399c9 |

B?n m? hash c?u h?nh kh?p Freeze Manifest K17.
Hai m? hash d? li?u ???c x?c minh kh?ng thay ??i
tr??c v? sau khi ??nh gi?.

## 5. Giao th?c Zero Data Leakage

- Chia d? li?u theo th?i gian.
- Train ch? ch?a c?a s? b?nh th??ng.
- Kho?ng ??m t?i thi?u 60 ph?t.
- Kh?ng giao nhau gi?a Train v? Test trong t?ng fold.
- Kh?i t?o detector m?i cho m?i fold.
- Isolation Forest gi? nguy?n q=0.99 v? seed=42.
- ??nh gi? 7 k?ch b?n v?i t?ng c?ng 13 folds.

### 5.1. K?t qu? ki?m ??nh ph?n chia d? li?u

| Scenario | Fold | Train | Gap | Test | Train alerts | Test alerts | Gap sec | Overlap | Result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| holdout_80_20 | 0 | 48574 | 11 | 12357 | 0 | 155 | 3600 | 0 | PASS |
| holdout_75_25 | 0 | 45545 | 11 | 15449 | 0 | 218 | 3600 | 0 | PASS |
| holdout_70_30 | 0 | 42479 | 11 | 18541 | 0 | 244 | 3600 | 0 | PASS |
| holdout_60_40 | 0 | 36368 | 11 | 24725 | 0 | 315 | 3600 | 0 | PASS |
| holdout_episodes_70_30 | 0 | 38132 | 133 | 22814 | 0 | 292 | 40500 | 0 | PASS |
| expanding_cv | 0 | 24288 | 11 | 9265 | 0 | 248 | 3600 | 0 | PASS |
| expanding_cv | 1 | 33316 | 11 | 9265 | 0 | 113 | 3600 | 0 | PASS |
| expanding_cv | 2 | 42479 | 11 | 9265 | 0 | 151 | 3600 | 0 | PASS |
| expanding_cv | 3 | 51604 | 11 | 9265 | 0 | 93 | 3600 | 0 | PASS |
| rolling_cv | 0 | 24288 | 11 | 9277 | 0 | 248 | 3600 | 0 | PASS |
| rolling_cv | 1 | 24225 | 11 | 9277 | 0 | 113 | 3600 | 0 | PASS |
| rolling_cv | 2 | 24210 | 11 | 9277 | 0 | 151 | 3600 | 0 | PASS |
| rolling_cv | 3 | 24363 | 11 | 9265 | 0 | 93 | 3600 | 0 | PASS |

## 6. Th?c thi ??nh gi?

L?nh th?c thi:

    python -X utf8 -u src/evaluation/runner.py --config config/experiment.yaml

Runner exit code: 0.

L?n ch?y ??u ti?n g?p UnicodeEncodeError do stdout
s? d?ng cp1252. Kh?c ph?c b?ng UTF-8 tr?n PowerShell,
kh?ng thay ??i m? ngu?n v? c?u h?nh.

## 7. K?t qu? Mean ? Std

?? l?ch chu?n t?ng h?p s? d?ng ddof=0.
K?ch b?n Holdout c? m?t fold n?n Std b?ng 0.

| Scenario | Detector | Folds | Precision | Recall | F1 | Accuracy | MCC |
| --- | --- | --- | --- | --- | --- | --- | --- |
| expanding_cv | Baseline_ZScore | 4 | 0.1529 ? 0.1101 | 0.0902 ? 0.0979 | 0.0991 ? 0.0969 | 0.9801 ? 0.0077 | 0.1006 ? 0.0944 |
| expanding_cv | Isolation_Forest | 4 | 0.5673 ? 0.1746 | 0.1079 ? 0.0733 | 0.1768 ? 0.1132 | 0.9842 ? 0.0071 | 0.2363 ? 0.1235 |
| expanding_cv | Rule_FATAL | 4 | 0.6061 ? 0.0836 | 0.9821 ? 0.0246 | 0.7463 ? 0.0670 | 0.9894 ? 0.0033 | 0.7655 ? 0.0572 |
| holdout_60_40 | Baseline_ZScore | 1 | 0.0577 ? 0.0000 | 0.0190 ? 0.0000 | 0.0286 ? 0.0000 | 0.9835 ? 0.0000 | 0.0261 ? 0.0000 |
| holdout_60_40 | Isolation_Forest | 1 | 0.7705 ? 0.0000 | 0.1492 ? 0.0000 | 0.2500 ? 0.0000 | 0.9886 ? 0.0000 | 0.3360 ? 0.0000 |
| holdout_60_40 | Rule_FATAL | 1 | 0.5543 ? 0.0000 | 0.9714 ? 0.0000 | 0.7059 ? 0.0000 | 0.9897 ? 0.0000 | 0.7298 ? 0.0000 |
| holdout_70_30 | Baseline_ZScore | 1 | 0.2196 ? 0.0000 | 0.1926 ? 0.0000 | 0.2052 ? 0.0000 | 0.9804 ? 0.0000 | 0.1958 ? 0.0000 |
| holdout_70_30 | Isolation_Forest | 1 | 0.7931 ? 0.0000 | 0.1885 ? 0.0000 | 0.3046 ? 0.0000 | 0.9887 ? 0.0000 | 0.3834 ? 0.0000 |
| holdout_70_30 | Rule_FATAL | 1 | 0.5995 ? 0.0000 | 0.9631 ? 0.0000 | 0.7390 ? 0.0000 | 0.9910 ? 0.0000 | 0.7561 ? 0.0000 |
| holdout_75_25 | Baseline_ZScore | 1 | 0.3583 ? 0.0000 | 0.1972 ? 0.0000 | 0.2544 ? 0.0000 | 0.9837 ? 0.0000 | 0.2582 ? 0.0000 |
| holdout_75_25 | Isolation_Forest | 1 | 0.8545 ? 0.0000 | 0.2156 ? 0.0000 | 0.3443 ? 0.0000 | 0.9884 ? 0.0000 | 0.4259 ? 0.0000 |
| holdout_75_25 | Rule_FATAL | 1 | 0.7026 ? 0.0000 | 0.9862 ? 0.0000 | 0.8206 ? 0.0000 | 0.9939 ? 0.0000 | 0.8298 ? 0.0000 |
| holdout_80_20 | Baseline_ZScore | 1 | 0.3750 ? 0.0000 | 0.1935 ? 0.0000 | 0.2553 ? 0.0000 | 0.9858 ? 0.0000 | 0.2629 ? 0.0000 |
| holdout_80_20 | Isolation_Forest | 1 | 0.8261 ? 0.0000 | 0.2452 ? 0.0000 | 0.3781 ? 0.0000 | 0.9899 ? 0.0000 | 0.4468 ? 0.0000 |
| holdout_80_20 | Rule_FATAL | 1 | 0.7078 ? 0.0000 | 1.0000 ? 0.0000 | 0.8289 ? 0.0000 | 0.9948 ? 0.0000 | 0.8391 ? 0.0000 |
| holdout_episodes_70_30 | Baseline_ZScore | 1 | 0.2033 ? 0.0000 | 0.1678 ? 0.0000 | 0.1839 ? 0.0000 | 0.9809 ? 0.0000 | 0.1751 ? 0.0000 |
| holdout_episodes_70_30 | Isolation_Forest | 1 | 0.7843 ? 0.0000 | 0.1370 ? 0.0000 | 0.2332 ? 0.0000 | 0.9885 ? 0.0000 | 0.3249 ? 0.0000 |
| holdout_episodes_70_30 | Rule_FATAL | 1 | 0.5593 ? 0.0000 | 0.9692 ? 0.0000 | 0.7093 ? 0.0000 | 0.9898 ? 0.0000 | 0.7322 ? 0.0000 |
| rolling_cv | Baseline_ZScore | 4 | 0.2133 ? 0.1090 | 0.1724 ? 0.1454 | 0.1768 ? 0.1416 | 0.9791 ? 0.0068 | 0.1737 ? 0.1362 |
| rolling_cv | Isolation_Forest | 4 | 0.5465 ? 0.1990 | 0.1274 ? 0.1170 | 0.1963 ? 0.1667 | 0.9845 ? 0.0071 | 0.2459 ? 0.1694 |
| rolling_cv | Rule_FATAL | 4 | 0.6061 ? 0.0836 | 0.9821 ? 0.0246 | 0.7463 ? 0.0670 | 0.9895 ? 0.0033 | 0.7655 ? 0.0572 |

## 8. Confusion Matrix - Holdout 80/20

| Detector | TP | FP | FN | TN | F1 | MCC |
| --- | --- | --- | --- | --- | --- | --- |
| Rule_FATAL | 155 | 64 | 0 | 12138 | 0.8289 | 0.8391 |
| Baseline_ZScore | 30 | 50 | 125 | 12152 | 0.2553 | 0.2629 |
| Isolation_Forest | 38 | 8 | 117 | 12194 | 0.3781 | 0.4468 |

## 9. Ph?n t?ch k?t qu?

### 9.1. Rule_FATAL

??t F1 cao nh?t trong c? 7 k?ch b?n.
Holdout 80/20 ph?t hi?n ?? 155 c?a s? b?t th??ng,
v?i Recall b?ng 1.0000.

K?t qu? c?n ???c gi?i th?ch theo ??c th? nh?n BGL
c? li?n h? ch?t ch? v?i severity FATAL/FAILURE.
Kh?ng suy r?ng hi?u qu? t??ng ???ng cho m?i ngu?n log.

### 9.2. Isolation Forest

Precision cao ? c?c k?ch b?n Holdout nh?ng Recall th?p.
Holdout 80/20 c? 8 FP v? 117 FN.

K?t qu? ph?n ?nh s? ??nh ??i gi?a h?n ch? b?o nh?m
v? kh? n?ng ph?t hi?n b?t th??ng v?i q=0.99.
Kh?ng ?i?u ch?nh ng??ng d?a tr?n k?t qu? Test.

### 9.3. Baseline_ZScore

F1 th?p nh?t trong c? 7 k?ch b?n.
??c tr?ng s? l??ng log kh?ng nh?n di?n ??y ?? c?c
b?t th??ng li?n quan ??n ng? ngh?a v? severity.

### 9.4. Cross Validation

Expanding CV v? Rolling CV cho ph?p quan s?t s?
thay ??i hi?u qu? theo ph?m vi Train c?a t?ng fold.

Rule_FATAL c? F1 gi?ng nhau ? hai giao th?c v? s? d?ng
lu?t c? ??nh; c?c detector h?c t? Train c? th? thay ??i
d? ?o?n theo ph?m vi d? li?u hu?n luy?n.

## 10. ??i chi?u v?i H7 v? l?ch s? s? d?ng Test

Tr??c th?i ?i?m freeze 25/12/2026, H7 ?? ??nh gi?
c? 7 k?ch b?n tr?n Test BGL. Vi?c l?a ch?n si?u tham s?
c?a H7 th?c hi?n tr?n validation t?ch t? Train.

C?u h?nh q=0.99 ???c gi? theo quy?t ??nh ng?y 15/12/2026,
t??ng ?ng IF_default c?a H7.

K?t qu? T7 nh?n chung nh?t qu?n v?i xu h??ng H7.
K?ch b?n episode c? sai kh?c metric nh?, ch?a kh?ng ??nh
t?ng prediction gi?ng h?t H7.

Hai CSV c? t?i freeze tag ch?a k?t qu? tr?n quy m?
Test nh? h?n. Holdout 80/20 tr??c ?? c? 1.227 c?a s? Test,
trong khi T7 s? d?ng 12.357 c?a s? Test.

T7 l? ki?m ch?ng t?i l?p ??c l?p tr?n c?u h?nh ??ng b?ng,
kh?ng ph?i l?n ??u t?p Test BGL ???c s? d?ng.

## 11. Ki?m ??nh ??c l?p k?t qu?

| N?i dung | K?t qu? |
|---|---|
| Scenarios | 7/7 PASS |
| Frozen folds | 13/13 PASS |
| Detector-fold results | 39/39 PASS |
| Prediction rows | 504.126/504.126 PASS |
| Unique prediction keys | PASS |
| Binary labels | PASS |
| Finite scores | PASS |
| Test timestamp alignment | PASS |
| Ground truth alignment | PASS |
| Confusion matrices | PASS |
| Precision, Recall, F1, Accuracy, MCC | PASS |
| Mean and Std | 21/21 PASS |
| Audit exit code | 0 |

C?c metrics ???c ??i so?t l?i tr?c ti?p t? predictions
v? ground truth, kh?ng g?i h?m t?nh metrics c?a Runner.

## 12. T?nh to?n v?n sau ??nh gi?

- HEAD t?i th?i ?i?m ??nh gi? kh?p freeze commit.
- Kh?ng c? thay ??i n?i dung src/ v? config/.
- Post-evaluation SHA-256 integrity: 6/6 PASS.
- Kh?ng thay ??i threshold ho?c si?u tham s?.

## 13. B?ng ch?ng ??u ra

SHA-256 ???c ghi nh?n tr?n byte th?c t? c?a file
sau l?n ch?y T7 t?i m?y Independent Tester.

| T?p | Bytes | SHA-256 |
| --- | --- | --- |
| evaluation_folds_raw.csv | 6012 | b6dc9b009b20bbf32b1fa6efd6c909834ef28989ec87b6520417a824d7003355 |
| evaluation_mean_std_summary.csv | 5581 | 654a381fe2f704d9164e92a459f3ed6be560de1418ab0125083c5b65dbaf1b61 |
| baseline_predictions.csv | 26580902 | 0aaf0e05dca1ea487dc564eb73f801189ca3d3755edd74f65caaf22bd4ed9258 |

File baseline_predictions.csv ???c l?u local theo
quy ??nh .gitignore c?a repository.

## 14. Gi?i h?n nghi?n c?u

- BGL c? m?t c?n b?ng l?p nghi?m tr?ng.
- Nh?n BGL c? t??ng quan m?nh v?i severity.
- C?c t?p Test c? th? tr?ng nhau gi?a c?c k?ch b?n.
- 504.126 prediction rows kh?ng ph?i s? c?a s? ??c l?p.
- Ch?a th? kh?ng ??nh hi?u qu? t??ng ???ng tr?n log VNPT NET.
- Ki?m ch?ng Frozen Model Bundle thu?c T8.
- Ph?n t?ch c?c v? d? FP/FN ?i?n h?nh thu?c T9.

## 15. K?t lu?n

T7 ?? ho?n th?nh ??nh gi? offline theo Evaluation Framework
ch?nh th?c tr?n to?n b? BGL v? c?u h?nh ??ng b?ng.

To?n b? ki?m ??nh k? thu?t v? ki?m tra li?m ch?nh ??u PASS.
K?t qu? ???c gi? nguy?n ?? ph?c v? nghi?m thu, kh?ng t?i
?u m? h?nh d?a tr?n Test.

Tr?ng th?i: **TECHNICAL PASS - Ch? reviewer nghi?m thu.**

## 16. T?i li?u tham chi?u

- [Issue #55](https://github.com/anhkiet7879/detect-anomaly-network-log/issues/55)
- [Test Plan](../../docs/test_plan.md)
- [Evaluation Framework](../../docs/evaluation_framework.md)
- [BGL Freeze Manifest](../../docs/bgl_freeze_manifest.md)
- [H7 Summary](../h7/h7_summary.md)
- [Chi ti?t k?t qu? 39 detector-fold](evaluation_folds_raw.csv)
- [B?ng t?ng h?p 21 k?t qu?](evaluation_mean_std_summary.csv)
