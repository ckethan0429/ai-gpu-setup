# Gemma 4 웹검색 최소 예제

이 예제는 `gemma4:31b`는 로컬에서 돌리고, 웹검색과 웹페이지 읽기만 Ollama 공식 API로 붙인다.

## 파일

- 스크립트: [gemma4_web_search_agent.py](/root/gemma4_web_search_agent.py)

## 구조

1. 로컬 Ollama의 `gemma4:31b`에 질문을 보낸다.
2. 모델이 `web_search` 또는 `web_fetch` 툴 호출을 요청하면
3. 스크립트가 Ollama 공식 `web_search` / `web_fetch` API를 대신 호출한다.
4. 그 결과를 다시 로컬 모델에 넣어 최종 답변을 받는다.

즉, 모델은 로컬이고 검색만 외부 API를 쓴다.

## 필요한 것

- 로컬 Ollama 실행 중
- 로컬 모델 `gemma4:31b` 다운로드 완료
- Ollama 계정의 API 키

공식 문서:

- Tool calling: https://docs.ollama.com/capabilities/tool-calling
- Web search: https://docs.ollama.com/capabilities/web-search
- Chat API: https://docs.ollama.com/api/chat

## 사전 설정

API 키를 환경변수로 넣는다.

```bash
export OLLAMA_API_KEY="여기에_발급한_API_KEY"
```

모델을 명시적으로 지정하고 싶으면:

```bash
export OLLAMA_MODEL="gemma4:31b"
```

## 실행 예시

현재 시점 정보가 필요한 질문:

```bash
python3 /root/gemma4_web_search_agent.py "오늘 NVIDIA 관련 주요 뉴스 3개만 한국어로 요약해줘."
```

툴 호출 내용을 같이 보고 싶으면:

```bash
python3 /root/gemma4_web_search_agent.py \
  --show-tool-output \
  "Gemma 4가 언제 공개됐는지 확인하고 출처 링크와 함께 알려줘."
```

모델을 바꿔서 실행:

```bash
python3 /root/gemma4_web_search_agent.py \
  --model gemma4:e4b \
  "Ollama web search API가 뭔지 설명해줘."
```

## 동작 방식 핵심

- 로컬 모델 호출: `http://127.0.0.1:11434/api/chat`
- 검색 API: `https://ollama.com/api/web_search`
- 본문 읽기 API: `https://ollama.com/api/web_fetch`

## 주의

- `OLLAMA_API_KEY`가 없으면 웹검색 툴 호출 시 실패한다.
- 최신 정보 질문이 아니면 모델이 툴을 안 쓸 수도 있다.
- 검색 결과와 fetch 본문은 토큰 낭비를 막기 위해 일부 잘라서 넣는다.

