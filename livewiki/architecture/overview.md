---
title: Architecture overview
owner: generated
---

# Architecture overview

This repository has **132 files** documented and **53 code symbols** indexed, organized into **48 folders** with **0 documented dependencies** between them.

The diagrams below are rebuilt by `livewiki init`; the folder pages they link to are written by `livewiki init --batch` or by hand.

Folders are listed most-important first and link only to pages that exist. Tests and tooling live in a separate inventory.

## Product folders

<a id="app-app"></a>

### App app folder

**2** files, **27** documented code symbols

Representative paths:

- `smoke/app/app/__init__.py`
- `smoke/app/app/main.py`

Pages: [class diagram](../diagrams/app-app.classes.mmd)

Depends on: none

Used by: none

<a id="build"></a>

### Build folder

**8** files, **16** documented code symbols

Representative paths:

- `platform/gpu-platform/build/Dockerfile.rocky98-container-toolkit`
- `platform/gpu-platform/build/Dockerfile.rocky98-gpu-operator`
- `platform/gpu-platform/build/Dockerfile.rocky98-k8s-device-plugin`

Depends on: none

Used by: none

<a id="airgap"></a>

### Airgap folder

**1** file, **0** documented code symbols

Representative paths:

- `airgap/README.md`

Depends on: none

Used by: none

<a id="airgap-runbooks"></a>

### Airgap runbooks folder

**4** files, **0** documented code symbols

Representative paths:

- `airgap/runbooks/FULL_IMPORT_MANUAL.md`
- `airgap/runbooks/README.md`
- `airgap/runbooks/slm-smoke-test-api_0.3-vllm-dynamic-pip-removed_README.md`

Depends on: none

Used by: none

<a id="airnd-dev"></a>

### Airnd dev folder

**2** files, **0** documented code symbols

Representative paths:

- `cicd/gitops/overlays/airnd-dev/deployment-patch.yaml`
- `cicd/gitops/overlays/airnd-dev/kustomization.yaml`

Depends on: none

Used by: none

<a id="airnd-prod"></a>

### Airnd prod folder

**2** files, **0** documented code symbols

Representative paths:

- `cicd/gitops/overlays/airnd-prod/deployment-patch.yaml`
- `cicd/gitops/overlays/airnd-prod/kustomization.yaml`

Depends on: none

Used by: none

<a id="argocd"></a>

### Argocd folder

**4** files, **0** documented code symbols

Representative paths:

- `cicd/argocd/README.md`
- `cicd/argocd/application-dev.yaml`
- `cicd/argocd/application-prod.yaml`

Depends on: none

Used by: none

<a id="automation"></a>

### Automation folder

**5** files, **0** documented code symbols

Representative paths:

- `automation/INSTALLATION_STATUS.md`
- `automation/README.md`
- `automation/auto_sync_once.sh`

Depends on: none

Used by: none

<a id="base"></a>

### Base folder

**4** files, **0** documented code symbols

Representative paths:

- `cicd/gitops/base/deployment.yaml`
- `cicd/gitops/base/kustomization.yaml`
- `cicd/gitops/base/service.yaml`

Depends on: none

Used by: none

<a id="base_image"></a>

### Base image folder

**2** files, **0** documented code symbols

Representative paths:

- `cicd/airgap/base_image/Dockerfile.repack-nonroot`
- `cicd/airgap/base_image/README.md`

Depends on: none

Used by: none

<a id="checksums"></a>

### Checksums folder

**1** file, **0** documented code symbols

Representative paths:

- `airgap/checksums/slm-smoke-test-api_0.3-vllm-dynamic-pip-removed.tar.sha256`

Depends on: none

Used by: none

<a id="cicd-airgap"></a>

### Cicd airgap folder

**2** files, **0** documented code symbols

Representative paths:

- `cicd/airgap/01_import_and_internal_assets.md`
- `cicd/airgap/02_replacement_values.env.example`

Depends on: none

Used by: none

<a id="cicd-runbooks"></a>

### Cicd runbooks folder

**4** files, **0** documented code symbols

Representative paths:

- `cicd/runbooks/01_initial_setup.md`
- `cicd/runbooks/02_release_dev_to_prod.md`
- `cicd/runbooks/03_rollback.md`

Depends on: none

Used by: none

<a id="cicd-security"></a>

### Cicd security folder

**8** files, **0** documented code symbols

Representative paths:

- `cicd/security/change_approval_template.md`
- `cicd/security/exception_register.csv`
- `cicd/security/image_inventory.csv`

Depends on: none

Used by: none

<a id="common"></a>

### Common folder

**4** files, **0** documented code symbols

Representative paths:

- `cicd/platform/policies/common/allow-approved-client-ingress.yaml`
- `cicd/platform/policies/common/allow-dns.yaml`
- `cicd/platform/policies/common/allow-vllm-egress.yaml`

Depends on: none

Used by: none

<a id="examples"></a>

### Examples folder

**3** files, **0** documented code symbols

Representative paths:

- `cicd/platform/policies/examples/README.md`
- `cicd/platform/policies/examples/harbor-only-validating-admission-policy.example.yaml`
- `cicd/platform/policies/examples/resourcequota.example.yaml`

Depends on: none

Used by: none

<a id="fallback-reference"></a>

### Fallback reference folder

**8** files, **0** documented code symbols

Representative paths:

- `platform/litellm/fallback-reference/LITELLM_INSTALL_COMMANDS.md`
- `platform/litellm/fallback-reference/README.md`
- `platform/litellm/fallback-reference/config.yaml`

Depends on: none

Used by: none

<a id="gitops"></a>

### Gitops folder

**1** file, **0** documented code symbols

Representative paths:

- `cicd/gitops/README.md`

Depends on: none

Used by: none

<a id="gpu-platform"></a>

### Gpu platform folder

**2** files, **0** documented code symbols

Representative paths:

- `platform/gpu-platform/IMAGE_INVENTORY.tsv`
- `platform/gpu-platform/README.md`

Depends on: none

Used by: none

<a id="install"></a>

### Install folder

**3** files, **0** documented code symbols

Representative paths:

- `platform/kserve/install/README.md`
- `platform/kserve/install/install-profile.yaml`
- `platform/kserve/install/kserve-core-values.yaml`

Depends on: none

Used by: none

<a id="inventory"></a>

### Inventory folder

**3** files, **0** documented code symbols

Representative paths:

- `airgap/inventory/CONTENTS.dirs.txt`
- `airgap/inventory/CONTENTS.files.tsv`
- `airgap/inventory/EXPORT_METADATA.tsv`

Depends on: none

Used by: none

<a id="jenkins"></a>

### Jenkins folder

**2** files, **0** documented code symbols

Representative paths:

- `cicd/jenkins/casc.yaml`
- `cicd/jenkins/plugins.txt`

Depends on: none

Used by: none

<a id="kserve"></a>

### Kserve folder

**1** file, **0** documented code symbols

Representative paths:

- `platform/kserve/README.md`

Depends on: none

Used by: none

<a id="lifecycle-smoke"></a>

### Lifecycle smoke folder

**2** files, **0** documented code symbols

Representative paths:

- `platform/kserve/labs/lifecycle-smoke/inferenceservice.yaml`
- `platform/kserve/labs/lifecycle-smoke/namespace.yaml`

Depends on: none

Used by: none

<a id="litellm"></a>

### Litellm folder

**1** file, **0** documented code symbols

Representative paths:

- `platform/litellm/README.md`

Depends on: none

Used by: none

<a id="manifests"></a>

### Manifests folder

**6** files, **0** documented code symbols

Representative paths:

- `platform/gpu-platform/manifests/containerd-import-helper.yaml`
- `platform/gpu-platform/manifests/gpu-alloc-smoke-pod.yaml`
- `platform/gpu-platform/manifests/smoke-dynamic-api-test.yaml`

Depends on: none

Used by: none

<a id="modelscan"></a>

### Modelscan folder

**2** files, **0** documented code symbols

Representative paths:

- `security/modelscan/modelscan_result_judgement_20260714.csv`
- `security/modelscan/modelscan_result_judgement_20260714.md`

Depends on: none

Used by: none

<a id="namespaces"></a>

### Namespaces folder

**2** files, **0** documented code symbols

Representative paths:

- `cicd/platform/namespaces/airnd-dev.yaml`
- `cicd/platform/namespaces/airnd-prod.yaml`

Depends on: none

Used by: none

<a id="platform"></a>

### Platform folder

**1** file, **0** documented code symbols

Representative paths:

- `cicd/platform/README.md`

Depends on: none

Used by: none

<a id="rbac"></a>

### Rbac folder

**1** file, **0** documented code symbols

Representative paths:

- `cicd/platform/rbac/namespace-observer.yaml`

Depends on: none

Used by: none

<a id="reference-fallback"></a>

### Reference fallback folder

**4** files, **0** documented code symbols

Representative paths:

- `platform/kserve/reference-fallback/README.md`
- `platform/kserve/reference-fallback/gpt-oss-120b-isvc.yaml`
- `platform/kserve/reference-fallback/gpt-oss-20b-isvc.yaml`

Depends on: none

Used by: none

<a id="reports"></a>

### Reports folder

**3** files, **0** documented code symbols

Representative paths:

- `platform/gpu-platform/reports/gpu_operator_install_result_20260722.md`
- `platform/gpu-platform/reports/rocky98-gpu-operator_v26.3.3-repack.trivy_summary.md`
- `platform/gpu-platform/reports/rocky_required_images_serving_test_20260722.md`

Depends on: none

Used by: none

<a id="root"></a>

### Repository

**2** files, **0** documented code symbols

Representative paths:

- `README.md`
- `SECURITY.md`

Depends on: none

Used by: none

<a id="sbom"></a>

### Sbom folder

**1** file, **0** documented code symbols

Representative paths:

- `security/sbom/file_level_sbom_summary_20260714.md`

Depends on: none

Used by: none

<a id="security"></a>

### Security folder

**2** files, **0** documented code symbols

Representative paths:

- `security/slm-smoke-test-api_0.3_pip_removal_verification_20260721.md`
- `security/slm-smoke-test-api_0.3_update_summary_20260721.md`

Depends on: none

Used by: none

<a id="selector-persistence"></a>

### Selector persistence folder

**5** files, **0** documented code symbols

Representative paths:

- `evidence/selector-persistence/00-namespace-service.yaml`
- `evidence/selector-persistence/01-standalone-pods.yaml`
- `evidence/selector-persistence/02-deployments.yaml`

Depends on: none

Used by: none

<a id="smoke-app"></a>

### Smoke app folder

**2** files, **0** documented code symbols

Representative paths:

- `smoke/app/README.md`
- `smoke/app/requirements.txt`

Depends on: none

Used by: none

<a id="systemd"></a>

### Systemd folder

**1** file, **0** documented code symbols

Representative paths:

- `automation/systemd/llmservingops-auto-sync.service`

Depends on: none

Used by: none

<a id="three-model-smoke"></a>

### Three model smoke folder

**4** files, **0** documented code symbols

Representative paths:

- `platform/kserve/labs/three-model-smoke/README.md`
- `platform/kserve/labs/three-model-smoke/models.yaml`
- `platform/kserve/labs/three-model-smoke/namespaces.yaml`

Depends on: none

Used by: none

<a id="trivy"></a>

### Trivy folder

**2** files, **0** documented code symbols

Representative paths:

- `security/trivy/rocky98-vllm_0.23.0-py31212-pip-removed.vuln.txt`
- `security/trivy/slm-smoke-test-api_0.3-vllm-dynamic-pip-removed.vuln.txt`

Depends on: none

Used by: none

## Auxiliary areas

This repository has **8 auxiliary areas** for tests, fixtures, tooling, benchmarks, or repository documentation. Open the complete [Auxiliary areas](../auxiliary/index.md) inventory.

## Diagrams

### Structure

Map of the repository's folders and files.

```mermaid
%% livewiki/architecture/structure.mmd
```

Open the raw file: [structure.mmd](structure.mmd)

### Folder dependencies

Import graph between folders.

```mermaid
%% livewiki/architecture/modules.mmd
```

Open the raw file: [modules.mmd](modules.mmd)

---

Generated by `livewiki init`. Refresh with `livewiki index` + manual edits, or run `livewiki init --batch` to generate the folder and file pages.
