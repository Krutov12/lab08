# lab08 — DAST, OWASP ZAP

![macOS](https://img.shields.io/badge/macOS-ARM64-111111?logo=apple&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-29.2.1-2496ED?logo=docker&logoColor=white)
![ZAP](https://img.shields.io/badge/OWASP_ZAP-baseline-111111)

Стенд Flask слушает только `127.0.0.1:18081`. Порт 8080 на машине был занят другим контейнером, его не останавливал.

Первый прогон ZAP baseline: 0 FAIL, 13 WARN. После правок в `app.py` и `Dockerfile` повторный прогон в отчёте. Отчёты сканера в git не входят.

Образ ZAP: `ghcr.io/zaproxy/zaproxy:stable`, дайджест `sha256:d0fa70b1d435b883ed66ab97f8b50a5406dc75e9fbaeef80a8884293c8f9437c`.

## Обвязка

В корне: `LICENSE` (MIT, 2026, Крутов Алексей), `NOTICE`, `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`.

## Проверка

```bash
docker compose config
```
