# Arcane 비공식 한국어 패치 빌드 저장소

> **안내 (Disclaimer)**  
> 이 저장소는 **개인 사용 목적의 비공식 한국어 패치 자동 빌드 저장소**입니다.  
> [Arcane](https://github.com/getarcaneapp/arcane) 공식 프로젝트 및 공식 배포 이미지(`ghcr.io/getarcaneapp/arcane`)와는 관련이 없습니다.

## 동작 방식

이 저장소에는 자체 애플리케이션 코드나 수정된 백엔드/프론트엔드 소스가 포함되어 있지 않습니다.  
GitHub Actions([build-ko.yml](.github/workflows/build-ko.yml)) 실행 시:

1. 공식 저장소(`https://github.com/getarcaneapp/arcane.git`)의 대상 릴리즈 태그를 직접 클론합니다.
   - `main` 브랜치 푸시 시: [custom-i18n/UPSTREAM_TAG](custom-i18n/UPSTREAM_TAG)에 고정된 기준 버전 태그로 빌드합니다.
   - 수동 실행(`workflow_dispatch`) 시: 입력한 태그(비워두면 공식 최신 릴리즈)로 빌드합니다.
2. [scripts/validate_i18n.py](scripts/validate_i18n.py)로 [custom-i18n/ko.json](custom-i18n/ko.json)의 무결성(JSON 문법, 중복 키, 키셋·순서, `{변수}`·개행·`<태그>` 보존, 금지 오역어)을 검증한 뒤 `upstream/frontend/messages/ko.json`에 주입합니다.
   - 번역 기준 태그와 다른 새 공식 릴리즈를 수동 빌드할 때는 `lenient` 모드로 동작하며, 아직 번역되지 않은 신규 키는 공식 `ko.json` → `en.json` 순으로 자동 보충하고 Job Summary에 번역 필요 목록을 출력합니다.
3. 공식 `docker/Dockerfile` 그대로 멀티 아키텍처(`linux/amd64`, `linux/arm64`) 이미지를 빌드하여 `ghcr.io/heeyoung224/arcane-manager`에 푸시합니다. *(저장소 이름은 `arcane`이지만 배포 이미지 이름은 `arcane-manager`입니다.)*

## 구성 파일

- `.github/workflows/build-ko.yml` — 공식 릴리즈 클론, 번역 검증·주입, 멀티 아키텍처 빌드 워크플로우
- `custom-i18n/ko.json` — 검수된 한국어 UI 번역 파일
- `custom-i18n/UPSTREAM_TAG` — 현재 번역 파일이 기준하는 공식 Arcane 릴리즈 태그
- `scripts/validate_i18n.py` — 로컬·CI 공용 한국어 번역 무결성 검증 및 병합 스크립트

## 이미지 사용 및 태그 정책

- `ghcr.io/heeyoung224/arcane-manager:latest` — 빌드 대상이 **공식 최신 릴리즈**일 때만 갱신됩니다(과거 버전 수동 재빌드 시 덮어쓰지 않음).
- `ghcr.io/heeyoung224/arcane-manager:vX.Y.Z` — 해당 공식 릴리즈 버전 기준 최신 한국어 빌드
- `ghcr.io/heeyoung224/arcane-manager:vX.Y.Z-ko.<shortsha>` — 특정 번역 커밋 기준 태그 (동일 커밋 재빌드 시 갱신)

```bash
docker pull ghcr.io/heeyoung224/arcane-manager:latest
```

## 빌드 실행 방법

- `custom-i18n/ko.json`, `custom-i18n/UPSTREAM_TAG`, `scripts/validate_i18n.py`, `.github/workflows/build-ko.yml` 변경 후 `main` 브랜치에 푸시하면 자동 빌드됩니다.
- 공식 Arcane 새 릴리즈가 출시되었을 때는 GitHub 저장소 **Actions** → **Build Arcane Korean Image** → **Run workflow**를 수동 실행하면 최신 태그로 바로 빌드할 수 있습니다.

## 라이선스 및 저작권 (License & Attribution)

- 본 저장소가 빌드·재배포하는 컨테이너 이미지의 원본 소프트웨어는 [Arcane (`getarcaneapp/arcane`)](https://github.com/getarcaneapp/arcane)이며, **BSD 3-Clause License** (`Copyright (c) 2025, Kyle Mendell`) 하에 배포됩니다.
- 원작자의 라이선스 전문과 저작권 고지는 [UPSTREAM_LICENSE](UPSTREAM_LICENSE) 파일에서 확인할 수 있습니다.
- 이 저장소는 원본 소스 코드를 호스팅하지 않고 한국어 번역 파일(`custom-i18n/ko.json`)과 빌드 워크플로우만 보관하며, 원작자 및 공식 프로젝트의 보증·후원과 무관합니다.
