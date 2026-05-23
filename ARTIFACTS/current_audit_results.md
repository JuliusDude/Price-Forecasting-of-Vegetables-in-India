# 🔍 Current Model Audit Verification Report

This report lists the status of the training and testing reports, verifying if previous issues have been resolved.

## Summary of Findings

- **Total Expected Models**: 32
- **Total Expected CSV Reports**: 64 (32 Training, 32 Testing)
- **CSV Reports Found**: 64
- **CSV Reports Missing**: 0
- **MAPE = 100% Issues**: 0
- **Mean Predicted = 0.0 Issues**: 0
- **Duplicate Files Found**: 0

## 1. Inventory of Missing Reports

✅ No missing reports found.

## 2. Issues Found in Report Metrics

### 🚨 MAPE = 100% or Mean Predicted = 0.0

✅ No MAPE=100% or Mean Predicted=0.0 issues found in current files.

## 3. Duplicate Report Verification

✅ No duplicate report files found.

## 4. Full Status of All Expected Reports

| Region | Vegetable | Model | Report Type | CSV Exists | TXT Exists | MAPE | Mean Predicted | N_samples | MD5 Hash |
|---|---|---|---|---|---|---|---|---|---|
| National | potato | ARIMA | Training | ✅ | ✅ | 2.9376% | 1213.304 | 1946 | dde7e828 |
| National | potato | ARIMA | Testing | ✅ | ✅ | 7.4187% | 1260.7126 | 3720 | 05fe6703 |
| National | potato | GRNN | Training | ✅ | ✅ | 1.4815% | 1262.1806 | 1542 | db9945aa |
| National | potato | GRNN | Testing | ✅ | ✅ | 9.2864% | 1247.5121 | 7830 | 1df2f4c9 |
| National | potato | XGBoost | Training | ✅ | ✅ | 2.243% | 1263.4672 | 1540 | cff40753 |
| National | potato | XGBoost | Testing | ✅ | ✅ | 4.8563% | 1035.4057 | 385 | b0a63656 |
| National | potato | lstm | Training | ✅ | ✅ | 3.9788% | 1248.4579 | 1341 | 9dd01dd1 |
| National | potato | lstm | Testing | ✅ | ✅ | 5.114% | 1242.5641 | 575 | 58078db3 |
| National | onion | ARIMA | Training | ✅ | ✅ | 5.5094% | 1677.4731 | 1946 | 66c3b22e |
| National | onion | ARIMA | Testing | ✅ | ✅ | 14.0155% | 1692.4719 | 3720 | 9e7314ea |
| National | onion | GRNN | Training | ✅ | ✅ | 3.0037% | 1792.0952 | 1542 | 88648f76 |
| National | onion | GRNN | Testing | ✅ | ✅ | 15.6023% | 1649.386 | 7830 | 12bbbb0e |
| National | onion | XGBoost | Training | ✅ | ✅ | 3.4573% | 1786.8504 | 1540 | f34a4d7b |
| National | onion | XGBoost | Testing | ✅ | ✅ | 5.5436% | 1206.5122 | 385 | 047bd146 |
| National | onion | lstm | Training | ✅ | ✅ | 5.7717% | 1694.3261 | 1341 | b087abb3 |
| National | onion | lstm | Testing | ✅ | ✅ | 7.288% | 1681.275 | 575 | cd9b7f99 |
| National | tomato | ARIMA | Training | ✅ | ✅ | 7.1717% | 1867.1429 | 1946 | b8700459 |
| National | tomato | ARIMA | Testing | ✅ | ✅ | 26.1714% | 2009.7942 | 3720 | 784156c7 |
| National | tomato | GRNN | Training | ✅ | ✅ | 6.2885% | 1819.1412 | 1542 | 19ba14f5 |
| National | tomato | GRNN | Testing | ✅ | ✅ | 27.8883% | 1891.2202 | 7830 | f276e9f4 |
| National | tomato | XGBoost | Training | ✅ | ✅ | 4.7982% | 1826.3537 | 1540 | 13f0eebc |
| National | tomato | XGBoost | Testing | ✅ | ✅ | 8.4606% | 2075.3667 | 385 | 5ff09ff5 |
| National | tomato | lstm | Training | ✅ | ✅ | 9.6887% | 1887.8706 | 1341 | 2e8dbc1c |
| National | tomato | lstm | Testing | ✅ | ✅ | 9.5706% | 2046.4362 | 575 | ea7b0eb6 |
| National | brinjal | ARIMA | Training | ✅ | ✅ | 10.444% | 2348.595 | 1946 | 9c90ed48 |
| National | brinjal | ARIMA | Testing | ✅ | ✅ | 15.8592% | 2362.0943 | 3720 | dd9d6f03 |
| National | brinjal | GRNN | Training | ✅ | ✅ | 9.2938% | 2265.51 | 1542 | f49a6820 |
| National | brinjal | GRNN | Testing | ✅ | ✅ | 17.0072% | 2253.7164 | 7830 | 8976af20 |
| National | brinjal | XGBoost | Training | ✅ | ✅ | 9.4141% | 2285.8148 | 1540 | f01541ac |
| National | brinjal | XGBoost | Testing | ✅ | ✅ | 9.6276% | 2583.6506 | 385 | 533199aa |
| National | brinjal | lstm | Training | ✅ | ✅ | 12.1488% | 2357.1208 | 1341 | e4d8dd49 |
| National | brinjal | lstm | Testing | ✅ | ✅ | 9.1556% | 2472.9187 | 575 | 5854cc02 |
| TN | potato | ARIMA | Training | ✅ | ✅ | 2.0126% | 4268.3315 | 662 | c5efa2b2 |
| TN | potato | ARIMA | Testing | ✅ | ✅ | 5.6281% | 4160.8291 | 2340 | 993c6fe4 |
| TN | potato | GRNN | Training | ✅ | ✅ | 0.0022% | 4513.0758 | 500 | 1daac6db |
| TN | potato | GRNN | Testing | ✅ | ✅ | 7.9885% | 4144.1101 | 2250 | 3b92dd6c |
| TN | potato | XGBoost | Training | ✅ | ✅ | 0.2364% | 4485.3383 | 512 | d1de698d |
| TN | potato | XGBoost | Testing | ✅ | ✅ | 7.7542% | 4163.2161 | 2220 | 59283a1c |
| TN | potato | lstm | Training | ✅ | ✅ | 3.463% | 4423.1626 | 521 | 1141570a |
| TN | potato | lstm | Testing | ✅ | ✅ | 7.6343% | 4001.4537 | 2430 | 07e2a84b |
| TN | onion | ARIMA | Training | ✅ | ✅ | 1.6083% | 3753.9472 | 988 | 41467ec3 |
| TN | onion | ARIMA | Testing | ✅ | ✅ | 7.2004% | 3673.7806 | 1680 | cb64a655 |
| TN | onion | GRNN | Training | ✅ | ✅ | 0.7998% | 4112.4386 | 523 | 69c8fdd1 |
| TN | onion | GRNN | Testing | ✅ | ✅ | 7.9288% | 3849.0402 | 2370 | a55fd933 |
| TN | onion | XGBoost | Training | ✅ | ✅ | 0.2623% | 3976.6114 | 773 | 313dd062 |
| TN | onion | XGBoost | Testing | ✅ | ✅ | 5.0592% | 2804.7041 | 194 | b3b9c9c2 |
| TN | onion | lstm | Training | ✅ | ✅ | 5.05% | 4207.1634 | 449 | 02eb5bf1 |
| TN | onion | lstm | Testing | ✅ | ✅ | 3.7494% | 2929.9455 | 193 | 4b7cea3a |
| TN | tomato | ARIMA | Training | ✅ | ✅ | 3.4701% | 2466.9353 | 913 | e46a8e06 |
| TN | tomato | ARIMA | Testing | ✅ | ✅ | 24.3242% | 2481.8004 | 1530 | 20d0ad90 |
| TN | tomato | GRNN | Training | ✅ | ✅ | 1.9301% | 2836.2888 | 506 | 6e855dba |
| TN | tomato | GRNN | Testing | ✅ | ✅ | 25.3548% | 2647.2597 | 2280 | 168af2c1 |
| TN | tomato | XGBoost | Training | ✅ | ✅ | 1.817% | 2375.3288 | 713 | d5bce6b8 |
| TN | tomato | XGBoost | Testing | ✅ | ✅ | 32.211% | 2525.5033 | 3270 | 714704b4 |
| TN | tomato | lstm | Training | ✅ | ✅ | 5.8796% | 2654.513 | 434 | 85a575b4 |
| TN | tomato | lstm | Testing | ✅ | ✅ | 5.9424% | 2933.0984 | 186 | 8a696615 |
| TN | brinjal | ARIMA | Training | ✅ | ✅ | 2.593% | 4156.7117 | 662 | b50a5f98 |
| TN | brinjal | ARIMA | Testing | ✅ | ✅ | 13.6278% | 4106.0067 | 990 | 64a1842c |
| TN | brinjal | GRNN | Training | ✅ | ✅ | 0.8016% | 4292.7486 | 500 | c0feec53 |
| TN | brinjal | GRNN | Testing | ✅ | ✅ | 15.7708% | 3994.5798 | 2250 | f03dc4d6 |
| TN | brinjal | XGBoost | Training | ✅ | ✅ | 0.2104% | 4269.4628 | 512 | cdc3b767 |
| TN | brinjal | XGBoost | Testing | ✅ | ✅ | 15.118% | 4039.4514 | 2220 | f00ec75c |
| TN | brinjal | lstm | Training | ✅ | ✅ | 4.4208% | 4201.2755 | 429 | 4a6d19bb |
| TN | brinjal | lstm | Testing | ✅ | ✅ | 5.0255% | 4018.577 | 184 | 7273901d |
