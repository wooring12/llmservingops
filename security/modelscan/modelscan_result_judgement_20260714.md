# modelscan 결과 판정 보고

- 작성시각: 2026-07-14 09:50:04 KST
- 대상 경로: `/data4/slm_image/EXPORT_NO_GPT_OSS_MODEL_20260714`

## 핵심 판단

`json_exit_code: 3`은 modelscan 코드 기준으로 `지원되는 스캔 대상 파일 없음`입니다. 따라서 `total_issues: 0`만 보고 PASS로 쓰면 안 됩니다.

| 모델 | 최종판정 | exit | 실제 스캔 파일 수 | 이슈 수 | 해석 |
|---|---|---:|---:|---:|---|
| gpt-oss-120b | N/A_NO_SUPPORTED_SCAN_TARGET | 3 | 0 | 0 | modelscan 지원 대상 파일이 없어 실제 스캔된 파일은 0개입니다. 취약점 0건을 PASS로 해석하면 안 됩니다. |
| KURE-v1 | N/A_NO_SUPPORTED_SCAN_TARGET | 3 | 0 | 0 | modelscan 지원 대상 파일이 없어 실제 스캔된 파일은 0개입니다. 취약점 0건을 PASS로 해석하면 안 됩니다. |
| kf-deberta-base | PASS_MODEL_SCAN | 0 | 1 | 0 | modelscan이 지원하는 파일을 실제 스캔했고 탐지 이슈가 없습니다. |
| kf-deberta-base-vllm-encoder | PASS_MODEL_SCAN | 0 | 1 | 0 | modelscan이 지원하는 파일을 실제 스캔했고 탐지 이슈가 없습니다. |

## 보고서에 써야 할 표현

- `kf-deberta-base` 및 `kf-deberta-base-vllm-encoder`: PyTorch checkpoint 내부 `pytorch_model/data.pkl`을 modelscan으로 실제 스캔했으며 탐지 이슈 없음.
- `KURE-v1` 및 `gpt-oss-120b`: safetensors 중심 모델로 modelscan 지원 대상 파일이 없어 실제 스캔 파일 수는 0개. modelscan 관점에서는 N/A로 표기하고, safetensors 포맷, BOM, 파일 목록, SHA, 출처 검증, garak 결과 등으로 보완 설명 필요.

## 최종 파일 위치

- Excel: `/data4/slm_image/EXPORT_NO_GPT_OSS_MODEL_20260714/reports/modelscan_result_judgement_20260714.xlsx`
- CSV: `/data4/slm_image/EXPORT_NO_GPT_OSS_MODEL_20260714/reports/modelscan_result_judgement_20260714.csv`
- JSON: `/data4/slm_image/EXPORT_NO_GPT_OSS_MODEL_20260714/reports/modelscan_result_judgement_20260714.json`
