# 🏛️ Mindulle Brand Studio (민들레 브랜드 스튜디오)
> **소나기 공방 및 민들레 생태계 최상위 브랜드 아이덴티티 & 아트 디렉션 총괄 기지 (SSOT)**

---

## 🎯 프로젝트 목적 및 위계 (Hierarchy)

본 레포지토리는 소나기·민들레 생태계의 모든 프로덕트가 준수해야 할 **최상위 브랜드 헌법(Visual Identity Charter)과 마스터 브랜드 에셋**을 단일 정본으로 관리합니다.

- **스튜디오 & 창작자**: 민들레 스튜디오 (Mindulle Atelier)
- **대외 공간 & 지면**: **민들레 정원 (Mindulle Garden)**
- **시각 조판 양식**: 신문지(Newsprint) 활판 인쇄 모더니즘 & 1도 보태니컬 에칭
- **내부 인프라 & 도구**: 소나기 엔진 (Sonagi Engine)

```
┌────────────────────────────────────────────────────────────────────────┐
│  [ Tier 1: BRAND ] 민들레 브랜드 스튜디오 (The Art Director)          │
│  • 본 레포지토리 (mindulle-brand) / Plane `BRAND`                      │
│  • 관리: VISUAL_IDENTITY_CHARTER, 마스터 로고 벡터, 에디토리얼 가이드  │
│  • 역할: 모든 프로덕트의 최상위 시각 헌법 및 매체별 톤앤매너 규정    │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │  (시각 헌법 하달 및 에셋 공급)
        ┌──────────────────────────┴──────────────────────────┐
        ▼                                                     ▼
┌───────────────────────────────┐     ┌──────────────────────────────────┐
│ [ Tier 2: MDS ] 엔지니어링    │     │ [ Tier 2: APPS ] 개별 서비스     │
│ • UI 컴포넌트 (@mindulle/ui)  │     │ • blog-sonagi-space (블로그 지면) │
│ • 토큰 파이프라인 (Tokens)    │     │ • sonagi-portfolio (포트폴리오)   │
│ • 순수 프론트엔드 코드 공장   │     │ • sonagi-swag (실물 굿즈/인쇄물)  │
└───────────────────────────────┘     └──────────────────────────────────┘
```

---

## 📜 핵심 규정 문서

1. **[시각 정체성 헌법 (Visual Identity Charter)](./docs/VISUAL_IDENTITY_CHARTER.md)**:
   - 85:15 조형 헌법 (85% 신문지 활판 인쇄 모더니즘 + 15% 1도 보태니컬 펜 선화 에칭)
   - 4대 절대 금지 안티패턴 (전면 아르누보 덩굴, 가상 롤플레잉/박물관 씰, 가독성 훼손 텍스처, 소프트 섀도우)
   - 3대 조형 기둥: The True 2px Stem, Weathered Stone Radius, Ink on Newsprint
2. **[마스터 브랜드 바이블 (Master Brand Bible v3.0)](./docs/MASTER_BRAND_BIBLE.md)**:
   - 마스터 인장 작도, 안전 여백(1X), 컬러 배색(60-30-10), 타이포그래피 스케일, 매체별 최소 규격
3. **[그래픽 모티프 시스템 (Brand Motif System)](./docs/BRAND_MOTIF_SYSTEM.md)**:
   - Sail Arc(흐름), Seed Orbit(집중), Axis Frame(구조) 3대 모티프 규격

---

## 🖨️ Stage 2 브랜드 에셋 & 터치포인트 파이프라인

- **정규 마스터 심볼 & 파비콘 (`THE SINGLE SEED`)**:
  - `assets/svg/brand/` (`mindulle-symbol-master.svg`, `mindulle-symbol-dark.svg`, `mindulle-symbol-light.svg`, `mindulle-lockup-horizontal.svg`, `mindulle-lockup-vertical.svg`)
  - `assets/svg/favicons/` (`favicon.svg`, `favicon-16.svg`, `favicon-32.svg`, `favicon-responsive.svg`)
- **정규 인장 & 락업 벡터**: `assets/svg/brand/seals/` (`master-seal-light.svg`, `master-seal-dark.svg`, `pilot-option2-classic-woodcut.svg`, `lockup-horizontal-light.svg`)
- **우드컷 보태니컬 에칭 모티프 (`currentColor`)**: `assets/svg/motifs/woodcut/` (`garden-botanical-etching.svg`, `motif-sprout.svg`, `motif-clock.svg`, `motif-pappus.svg`)
- **촉각적 프린트 터치포인트 플레이트 (`1600×1200 PNG`)**: `assets/png/touchpoints/`
  - `touchpoint-a-stationery-suite.png` — 350gsm 코튼 스테이셔너리 & 블라인드 디보싱 인장 스위트 (중립 스튜디오 정체성, 개인 연락처 0%)
  - `touchpoint-b-botanical-packaging.png` — 포레스트 북클로스 아카이브 슬립케이스, 코튼 벨리밴드 & 다이컷 행택 패키징
- **99designs 지원서 쇼케이스 시트 6점 (`1200×1500 PNG`)**: `assets/png/99designs-application/` (`01`~`05` Dec 2026 실서비스 + `06` 업그레이드된 아이덴티티/우드컷 모티프/터치포인트 통합 시트)

### 재생성 및 검증

```bash
python3 scripts/build_brand_touchpoints.py
python3 scripts/verify_stage2.py
```
