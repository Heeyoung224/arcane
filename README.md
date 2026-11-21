# Arcane 비공식 한국어 패치 빌드 저장소

> **안내 (Disclaimer)**  
> 이 저장소는 **개인 사용 목적의 비공식 한국어 패치 자동 빌드 저장소**입니다.  
> [Arcane](https://github.com/getarcaneapp/arcane) 공식 프로젝트 및 공식 배포 이미지(`ghcr.io/getarcaneapp/arcane`)와는 관련이 없습니다.

## 동작 방식

이 저장소에는 자체 애플리케이션 코드나 수정된 백엔드/프론트엔드 소스가 포함되어 있지 않습니다.  
GitHub Actions([build-ko.yml](.github/workflows/build-ko.yml)) 실행 시:

1. 공식 저장소(`https://github.com/getarcaneapp/arcane.git`)의 지정 릴리즈 태그(기본값: 최신 릴리즈)를 직접 클론합니다.
2. 공식 소스의 `frontend/messages/ko.json`만 이 저장소의 [custom-i18n/ko.json](custom-i18n/ko.json)으로 교체합니다.
3. 공식 `docker/Dockerfile` 그대로 멀티 아키텍처(`linux/amd64`, `linux/arm64`) 이미지를 빌드하여 `ghcr.io/heeyoung224/arcane-manager`에 푸시합니다.

## 구성 파일

- `.github/workflows/build-ko.yml` — 공식 릴리즈 클론 및 한국어 번역 주입·빌드 워크플로우
- `custom-i18n/ko.json` — 검수된 한국어 UI 번역 파일

## 빌드 실행 방법

- `custom-i18n/ko.json` 또는 `.github/workflows/build-ko.yml` 수정 후 푸시하면 최신 공식 릴리즈 기준으로 자동 빌드됩니다.
- 공식 Arcane 새 릴리즈가 출시되었을 때는 GitHub 저장소 **Actions** → **Build Arcane Korean Image** → **Run workflow**를 수동 실행하면 최신 태그로 다시 빌드됩니다.
