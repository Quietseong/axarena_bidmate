"""의존성 없는 .env 로더 — 비밀키(OPENROUTER_API_KEY 등)를 .env에서 환경변수로 적재.
라이브러리 import 시 자동 실행하지 않는다(부작용 방지); 엔트리/테스트가 명시 호출."""
import os


def load_dotenv(path: str = ".env") -> None:
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))
