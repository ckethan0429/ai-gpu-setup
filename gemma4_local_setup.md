# Gemma 4 로컬 LLM 설정 및 검증 기록

작성일: 2026-04-17 UTC

## 목적

로컬 환경에서 `Gemma 4`를 사용할 수 있는지 확인하고, 실제로 설치와 추론 검증까지 진행했다.

## 진행 요약

1. `Gemma 4`가 실제 공개된 모델인지 확인했다.
2. 현재 머신의 GPU, 메모리, 운영체제 상태를 점검했다.
3. `ollama` 설치 여부를 확인했다.
4. `Ollama`를 설치하고 서비스 상태를 확인했다.
5. `gemma4:e4b` 모델을 내려받았다.
6. API 호출로 실제 한국어 응답이 생성되는지 검증했다.
7. `ollama ps`로 모델이 GPU에 올라가는지 확인했다.
8. 상위 모델인 `gemma4:31b`를 추가로 내려받았다.
9. `gemma4:31b`의 초기 로드 시간, 응답, GPU 적재 상태를 검증했다.
10. `e4b`를 언로드하고 `31b`를 기본 활성 모델로 정리했다.

## 확인한 환경

- OS: Linux Ubuntu 6.8.0-107-generic x86_64
- GPU: `NVIDIA H200 NVL`
- NVIDIA Driver: `580.126.09`
- CUDA: `13.0`
- RAM: `62GiB`
- Ollama: `0.20.7`

## 핵심 결과

- `Gemma 4`는 실제 공개된 모델이다.
- 이 머신은 로컬 실행에 충분한 사양이다.
- `Ollama` 설치를 완료했다.
- `gemma4:e4b` 다운로드를 완료했다.
- API 호출로 실제 응답을 확인했다.
- `ollama ps` 기준 `100% GPU`로 로드된 상태를 확인했다.
- `gemma4:31b` 다운로드와 실제 추론 검증까지 완료했다.
- 현재는 `gemma4:31b`만 GPU에 로드된 상태로 정리했다.

## 실제로 실행한 커맨드

### 1. 환경 확인

```bash
which ollama
nvidia-smi
free -h
uname -a
```

### 2. Ollama 설치

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

### 3. 설치 및 서비스 확인

```bash
ollama --version
systemctl is-active ollama
ollama list
```

### 4. Gemma 4 E4B 모델 다운로드

```bash
ollama pull gemma4:e4b
```

### 5. 기본 CLI 실행 테스트

```bash
ollama run gemma4:e4b "한국어로 한 문장만 답해. 로컬 Gemma 4 테스트 성공이라고 말해."
```

### 6. API 방식 추론 테스트

```bash
curl -s http://127.0.0.1:11434/api/generate -d '{
  "model":"gemma4:e4b",
  "prompt":"한국어로 한 문장만 답해. 로컬 Gemma 4 테스트 성공이라고 말해.",
  "stream":false
}'
```

실사용 검증은 `chat` API로도 진행했다.

```bash
curl -s http://127.0.0.1:11434/api/chat -d '{
  "model":"gemma4:e4b",
  "think":false,
  "messages":[
    {
      "role":"user",
      "content":"한국어로 한 문장만 답해. 로컬 Gemma 4 테스트 성공이라고 말해."
    }
  ]
}'
```

### 7. 간단 응답 검증

```bash
curl -s http://127.0.0.1:11434/api/chat -d '{
  "model":"gemma4:e4b",
  "think":false,
  "stream":false,
  "messages":[
    {
      "role":"user",
      "content":"2+2는? 숫자만 답해."
    }
  ]
}'
```

### 8. 모델 로드 상태 확인

```bash
ollama ps
nvidia-smi
journalctl -u ollama -n 80 --no-pager
```

### 9. 더 큰 모델 `Gemma 4 31B` 다운로드

```bash
df -h /usr/share/ollama/.ollama/models
ollama pull gemma4:31b
```

### 10. `Gemma 4 31B` 추론 검증

```bash
curl -s http://127.0.0.1:11434/api/chat -d '{
  "model":"gemma4:31b",
  "think":false,
  "stream":false,
  "messages":[
    {
      "role":"user",
      "content":"한국어로 두 문장 이내로 답해. Gemma 4 31B 로컬 테스트가 성공했다고 말해."
    }
  ]
}'
```

```bash
curl -s http://127.0.0.1:11434/api/chat -d '{
  "model":"gemma4:31b",
  "think":false,
  "stream":false,
  "messages":[
    {
      "role":"user",
      "content":"2+2는? 숫자만 답해."
    }
  ]
}'
```

### 11. `e4b` 언로드 후 `31b`만 유지

```bash
ollama stop gemma4:e4b
ollama ps
nvidia-smi
```

## 검증 결과

### 응답 확인

API 호출 결과, 모델이 아래와 같이 정상 응답했다.

```text
로컬 Gemma 4 테스트 성공입니다.
```

간단 산수 검증 결과:

```text
4
```

### GPU 로드 확인

`ollama ps`에서 아래와 같은 상태를 확인했다.

```text
gemma4:e4b    ...    13 GB    100% GPU    131072
```

즉, 모델이 CPU fallback이 아니라 GPU에 정상 로드된 상태다.

## `Gemma 4 31B` 검증 결과

### 응답 확인

초기 로드 포함 첫 응답:

```text
Gemma 4 31B 로컬 테스트가 성공했습니다. 원활하게 작동하는 것을 확인했습니다.
```

간단 산수 검증 결과:

```text
4
```

### 측정된 시간

- 첫 요청 총 소요 시간: 약 `29.3초`
- 첫 요청 모델 로드 시간: 약 `28.7초`
- 워밍업 이후 간단 요청 총 소요 시간: 약 `14.9초`

### GPU 로드 확인

`31b`와 `e4b`가 동시에 올라간 시점에는 GPU 메모리 사용량이 약 `57GB`였다.

```text
gemma4:31b    ...    47 GB    100% GPU    262144
gemma4:e4b    ...    13 GB    100% GPU    131072
```

`e4b`를 내린 뒤에는 `31b`만 유지되며 GPU 메모리 사용량은 약 `44.6GB`였다.

```text
gemma4:31b    ...    47 GB    100% GPU    262144
```

### `nvidia-smi` 실제 출력

현재 `31b` 단독 로드 상태에서 확인한 `nvidia-smi` 결과:

```text
Fri Apr 17 06:14:53 2026
+-----------------------------------------------------------------------------------------+
| NVIDIA-SMI 580.126.09             Driver Version: 580.126.09     CUDA Version: 13.0     |
+-----------------------------------------+------------------------+----------------------+
| GPU  Name                 Persistence-M | Bus-Id          Disp.A | Volatile Uncorr. ECC |
| Fan  Temp   Perf          Pwr:Usage/Cap |           Memory-Usage | GPU-Util  Compute M. |
|                                         |                        |               MIG M. |
|=========================================+========================+======================|
|   0  NVIDIA H200 NVL                Off |   00000000:01:00.0 Off |                    0 |
| N/A   31C    P0            101W /  600W |   44627MiB / 143771MiB |      0%      Default |
|                                         |                        |             Disabled |
+-----------------------------------------+------------------------+----------------------+

+-----------------------------------------------------------------------------------------+
| Processes:                                                                              |
|  GPU   GI   CI              PID   Type   Process name                        GPU Memory |
|        ID   ID                                                               Usage      |
|=========================================================================================|
|    0   N/A  N/A           28253      C   /usr/local/bin/ollama                 44618MiB |
+-----------------------------------------------------------------------------------------+
```

## 지금 바로 사용하는 커맨드

### 대화형 사용

```bash
ollama run gemma4:31b
```

### API 사용

```bash
curl http://127.0.0.1:11434/api/chat -d '{
  "model":"gemma4:31b",
  "think":false,
  "stream":false,
  "messages":[
    {
      "role":"user",
      "content":"안녕, 한국어로 답해."
    }
  ]
}'
```

## 더 큰 모델 사용 커맨드

현재 하드웨어면 더 큰 Gemma 4 모델도 시도 가능하다.

### 26B

```bash
ollama pull gemma4:26b
ollama run gemma4:26b
```

### 31B

```bash
ollama pull gemma4:31b
ollama run gemma4:31b
```

## 현재 권장 기본 모델

현재 머신 기준으로는 `gemma4:e4b`보다 `gemma4:31b`를 기본 모델로 쓰는 편이 합리적이다.

- 이유 1: GPU 메모리에 여유롭게 올라간다.
- 이유 2: 더 큰 컨텍스트(`262144`)와 더 높은 품질을 기대할 수 있다.
- 이유 3: 지금 이미 다운로드와 검증이 끝났다.

## 참고 링크

- Google Gemma 4 발표: https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/
- Ollama Gemma 4 라이브러리: https://ollama.com/library/gemma4
- Ollama Thinking 기능 문서: https://docs.ollama.com/capabilities/thinking
