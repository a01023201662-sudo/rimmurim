# 림무림 명상 연동 v0.1.0 — 1.6 시험 빌드팩

## 구현
원본 RimMurim v0.1.0 Jobs.xml에서 확인한 3개 작업:
- RimMurim_Cultivate / JobDriver_Cultivate
- RimMurim_Job_Pyegwan / JobDriver_Pyegwan
- RimMurim_Job_Chamo / JobDriver_Chamo

Harmony로 각 MakeNewToils 결과를 감싸 지속형(Delay/Never) 작업의 기존 틱 콜백 실행 후 바닐라 Notify_Meditated를 호출합니다.
일반 이동이나 즉시 완료 Toil, 쓰러짐, 전투 징집, 다른 작업은 제외합니다.
Royalty가 활성화되고 실제 명상 가능(NeedsPsyfocus)한 경우 GainPsyfocus(null)를 실제 틱에 맞춰 호출합니다.
영능 연결이 없는 마법사도 tracker가 있으면 Notify_Meditated 호출 대상입니다.
IsCurrentlyMeditating getter를 보조 패치하되 작업과 최근 수련 틱을 확인합니다.
1.6 interval callback은 기존 일반 tickAction이 없을 때만 연결합니다.
원본 DLL, 작업 ID, 경지, 수련량, 오성, 폐관 진행, 저장 데이터를 변경하지 않습니다.
바닐라 명상 → 림무림 수련의 역방향 연동은 미구현입니다.
JobDef 직접 비교 또는 JobDriver_Meditate 자체를 패치한 외부 모드는 연동되지 않을 수 있습니다.
명상 집중 대상/명상 자리/애니메이션/명상 일정은 새로 부여하지 않습니다.
원래 수련 장소로 이동 중에도 명상하지 않도록 지속 Toil과 이동 상태를 검사합니다.
폐관의 특수 Toil 구조/수련 틱 콜백 사용 여부는 인게임 확인 필요합니다.

## 빌드 (GitHub Actions)
1. ZIP을 풀고 Source, RimMurimMeditationIntegration, .github 폴더를 저장소 루트에 업로드.
   .github/workflows/build.yml 누락 주의. GitHub 웹에서는 파일명으로 .github/workflows/build.yml 직접 생성 가능.
2. Actions > Build RimMurim Meditation 1.6 > Run workflow.
3. 성공 후 Artifacts의 RimMurim_Meditation_v0_1_0_Mod 다운로드.
4. 바깥 ZIP을 풀고 내부 RimMurim_Meditation_v0_1_0_Mod.zip도 풀어 모드 폴더 설치.
5. Assemblies/YJ.RimMurimMeditation.dll 파일 존재 확인.
   이 소스 빌드팩 자체는 설치용 완성 모드가 아닙니다.

## 모드 순서
Harmony → RimMurim → (Mana Odyssey/VPE 사용 중이면 해당 모드) → RimMurim - Meditation Integration
Royalty 활성 필요. Mana Odyssey와 VPE는 선택 사항. 테스트 전 세이브 복사 권장.

## 인게임 검증
[ ] Player.log에서 [RimMurim Meditation] drivers patched: 3/3 및 Psyfocus API: True
[ ] 일반 운기조식 원래 수련치 증가
[ ] 영능 없는 마나 오디세이 마법사 운기조식 중 마나코어 성장 게이지 증가
[ ] 영능 보유 무인 운기조식 중 영능 집중 증가
[ ] VPE 영능 경험치 증가
[ ] 참오 중 원래 오성 및 명상 성장 동시 증가
[ ] 폐관 중 원래 진행과 명상 성장 동시 증가
[ ] 수련 장소까지 이동 중에는 명상 성장 없음
[ ] 일반 명상, 비급 읽기, 일반 작업은 이전과 동일
[ ] 중단/수련 한도 도달 이후 추가 성장 없음
[ ] 기존 세이브 로드 정상, 오류 로그 없음

## 검증 범위
원본 ZIP에서 About.xml, RimMurim_Jobs.xml, RimMurim.dll 읽기 성공.
DLL 문자열에서 3개 JobDriver 및 MakeNewToils, tickAction, tickIntervalAction 확인.
원본 DLL 소스와 실제 콜백 IL 전체는 이번에 검증하지 못함.
현재 환경에는 .NET 컴파일러 및 RimWorld 실행 환경이 없으므로 컴파일/인게임 미검증.
Mana Odyssey/VPE의 실제 명상 감지 코드 미확보. 표준 알림/상태 판정에 기반한 시험판.
