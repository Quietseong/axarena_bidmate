from bidding_agent.models import Requirements

# 샘플1 공고/제안요청서의 '정량요건' (입찰공고문·제안요청서 유래 — DB와 무관한 정당한 입력).
# 완성본의 인력/실적 '정답 키'가 아니다: 과제용 DB는 별개의 업로드 입력이며, 매처는
# 업로드된 DB에서 이 요건에 맞는 부분집합을 선택한다. (docs/adr/0008 참조)
SAMPLE1_REQ = Requirements(
    task_name="2026 경북 글로벌 미래모빌리티 포럼 기획 및 운영 용역",
    min_career_months=36,
    similar_min_amount=25_000_000,
    similar_window_months=36,
)
