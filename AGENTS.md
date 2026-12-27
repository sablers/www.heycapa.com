# AGENTS.md — www.heycapa.com에서 일하는 사람·코딩 에이전트용

먼저 [README.md](README.md)를 읽어요. 문구는 `tools/i18n/<lang>.py`를 고치고 `python3 tools/build.py`로 `site/`를 다시 만들어 같이 커밋해요. 새 AI 공급자나 보관 기간 변경은 처리방침을 같은 날 고쳐요.

## 검증과 배포

- `python3 -B tools/test_build_check.py`로 생성 사이트를 검증해요. 모든 PR/main CI에서 같은 검사를 돌려요. 사이트·생성 도구 변경은 정확한 로컬 결과를 남겨요.
- main 머지는 배포하지 않아요. 운영 배포는 서명된 현재 main SHA와 성공한 동일 SHA CI를 확인한 뒤 `Deploy GitHub Pages` 수동 실행의 `source_sha`로 정확히 선택해요. 기존 Pages 환경·숨김 app-link 파일·배포 후 확인은 유지해요.

## 문서 규칙 (Capa 레포 공통, capa-server [ADR-0001](https://github.com/sablers/capa-server/blob/main/docs/decisions/0001-record-decisions.md))

- README와 문서는 **지금 사실만** 적어요. 바뀌면 그 자리를 고쳐 쓰고, 날짜별 경과·배포 기록을 덧붙이지 않아요. 경과는 git·PR이 기록해요.
- 다음 사람이 "이거 왜 있지? 빼도 되나?"를 물을 만한 결정은 `docs/decisions/NNNN-*.md` ADR로 남겨요(템플릿: [capa-server template](https://github.com/sablers/capa-server/blob/main/docs/decisions/template.md)). 결정이 바뀌면 옛 ADR은 `대체됨`으로 두고 새로 써요.
- 여러 레포에 걸친 제품 결정(가격 표시, 동의 흐름, 처리방침에 걸린 보관 기간 등)은 capa-server `docs/decisions/`에 있어요. 여기서는 링크해요.
- 아직 없는 기능은 PR이나 `제안됨` ADR에만, 문서엔 있는 것만.
