# FaceAttend — Sistema de Ponto por Reconhecimento Facial

Sistema completo de controle de ponto com reconhecimento facial em tempo real.

## Stack

| Camada | Tecnologia |
|---|---|
| Frontend | Next.js 14, TypeScript, TailwindCSS |
| Backend | Python, FastAPI, SQLAlchemy async |
| Reconhecimento | InsightFace (buffalo_l / ArcFace 512-dim) |
| Prova de vida | MediaPipe Face Mesh (EAR blink + head movement) |
| Banco de dados | PostgreSQL 16 + pgvector |
| Cache | Redis 7 |
| Infra | Docker, Docker Compose |

---

## Início Rápido

### Pré-requisitos

- Docker + Docker Compose v2
- 4 GB RAM mínimo (InsightFace carrega modelos ONNX)
- Webcam ou câmera IP (para reconhecimento)

### 1. Clonar e configurar variáveis

```bash
git clone <repo>
cd facial-attendance
cp .env.example .env
# Edite .env: troque SECRET_KEY e as senhas!
```

### 2. Subir os containers

```bash
docker compose up -d --build
```

Na primeira execução o InsightFace baixa os modelos buffalo_l (~300 MB).
Aguarde o backend ficar `healthy`:

```bash
docker compose logs -f backend
# Deve aparecer: "InsightFace model ready."
```

### 3. Acessar o sistema

| Serviço | URL |
|---|---|
| Frontend | http://localhost:3000 |
| API (Swagger) | http://localhost:8000/docs |
| API (ReDoc) | http://localhost:8000/redoc |

**Credenciais demo:**
- Email: `admin@empresa.com`
- Senha: `Admin@123`

---

## Fluxo de Uso

### Cadastrar funcionário

1. Acesse **Funcionários → Novo Funcionário**
2. Preencha nome, email, cargo, departamento
3. Faça upload de 3–5 fotos do rosto (diferentes ângulos e iluminações)
4. O backend extrai embeddings ArcFace e salva no pgvector

### Reconhecimento em tempo real

1. Acesse **Reconhecimento**
2. Clique em **Iniciar Reconhecimento**
3. O sistema:
   - Envia frames via WebSocket a cada 800ms
   - Extrai embedding do rosto detectado
   - Faz busca coseno no pgvector
   - Se similaridade > threshold (padrão 0.55) → identifica funcionário
   - Registra entrada/saída automaticamente (alternando)
   - Suprime registros duplicados dentro de 5 minutos

### Prova de vida (anti-fraude)

A cada 3 frames, o sistema envia um frame de liveness check:
- Detecta piscada de olho via Eye Aspect Ratio (EAR)
- Detecta movimento de cabeça via variância do ponto nasal
- Reconhecimentos por fotos impressas são bloqueados

---

## Arquitetura

```
facial-attendance/
├── backend/
│   └── app/
│       ├── main.py              # FastAPI app + lifespan
│       ├── config.py            # Settings (pydantic-settings)
│       ├── database.py          # Async SQLAlchemy engine
│       ├── models/              # SQLAlchemy ORM models
│       ├── schemas/             # Pydantic schemas (request/response)
│       ├── routers/             # FastAPI routers
│       │   ├── auth.py          # JWT login/register
│       │   ├── employees.py     # CRUD + photo upload
│       │   ├── recognition.py   # Frame recognition + WebSocket stream
│       │   ├── attendance.py    # Logs + stats
│       │   ├── reports.py       # Excel/PDF export
│       │   └── cameras.py       # Camera management
│       ├── services/
│       │   ├── face_recognition.py  # InsightFace wrapper + pgvector search
│       │   ├── liveness.py          # MediaPipe blink/movement detection
│       │   ├── attendance_service.py # Dedup + log logic
│       │   └── report_service.py    # openpyxl + reportlab
│       └── core/
│           ├── security.py          # JWT + bcrypt
│           ├── deps.py              # FastAPI dependencies (auth guards)
│           └── websocket_manager.py # Per-company WS broadcast
├── frontend/
│   └── src/
│       ├── app/                 # Next.js App Router pages
│       ├── components/          # React components
│       ├── hooks/               # useWebSocket, useCamera
│       ├── lib/                 # api.ts, auth.ts, websocket.ts
│       └── types/               # TypeScript interfaces
├── database/
│   └── init.sql                 # Schema + pgvector + seed data
└── docker-compose.yml
```

---

## API Endpoints

| Método | Endpoint | Descrição |
|---|---|---|
| POST | `/api/v1/auth/login` | Autenticar (retorna JWT) |
| GET | `/api/v1/auth/me` | Usuário atual |
| GET | `/api/v1/employees` | Listar funcionários |
| POST | `/api/v1/employees` | Criar funcionário |
| POST | `/api/v1/employees/{id}/photos` | Upload de fotos + gerar embeddings |
| POST | `/api/v1/recognition/frame` | Reconhecer face (REST) |
| WS | `/api/v1/recognition/stream/{company_id}` | Stream em tempo real |
| GET | `/api/v1/attendance` | Listar registros |
| GET | `/api/v1/attendance/stats` | Stats do dashboard |
| GET | `/api/v1/attendance/hourly` | Entradas por hora |
| POST | `/api/v1/attendance/manual` | Registro manual |
| GET | `/api/v1/reports/excel` | Exportar Excel |
| GET | `/api/v1/reports/pdf` | Exportar PDF |
| GET | `/api/v1/cameras` | Listar câmeras |

Documentação completa: http://localhost:8000/docs

---

## Banco de Dados

Tabelas principais:

```
companies          → multi-tenant: cada empresa isolada
users              → admins/managers com JWT
employees          → funcionários com schedule de trabalho
face_embeddings    → vetores 512-dim (ArcFace) via pgvector
attendance_logs    → registros de entrada/saída
cameras            → webcam local ou RTSP/HTTP
audit_logs         → auditoria de ações
```

Busca vetorial:
```sql
-- Encontrar embedding mais similar (coseno)
SELECT employee_id, 1 - (embedding <=> :query_vector) AS similarity
FROM face_embeddings
WHERE company_id = :company_id AND is_active = TRUE
ORDER BY embedding <=> :query_vector
LIMIT 1;
```

---

## Configuração

Variáveis importantes no `.env`:

| Variável | Padrão | Descrição |
|---|---|---|
| `SECRET_KEY` | — | **Troque em produção!** |
| `FACE_THRESHOLD` | `0.55` | Limiar de similaridade (0–1). Aumente para ser mais estrito |
| `DUPLICATE_WINDOW_MINUTES` | `5` | Janela de deduplicação de registros |
| `INSIGHTFACE_MODEL` | `buffalo_l` | Modelo InsightFace (`buffalo_l`, `buffalo_sc`) |
| `CORS_ORIGINS` | `http://localhost:3000` | Origens permitidas |

---

## GPU (Opcional)

Para usar GPU NVIDIA:

1. Instale [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html)
2. No `backend/requirements.txt`, troque `onnxruntime` por `onnxruntime-gpu`
3. No `backend/app/services/face_recognition.py`, troque `CPUExecutionProvider` por `CUDAExecutionProvider`

---

## Produção (Ubuntu)

```bash
# 1. Configure .env com SECRET_KEY forte e senhas seguras
# 2. Use ENVIRONMENT=production
# 3. Configure Nginx como proxy reverso
# 4. Use Let's Encrypt para HTTPS
# 5. Troque NEXT_PUBLIC_API_URL e NEXT_PUBLIC_WS_URL para domínio real
# 6. Use wss:// para WebSocket em produção

docker compose -f docker-compose.yml up -d --build
```

---

## LGPD

- Embeddings faciais são dados biométricos sensíveis
- Armazenados apenas como vetores (não imagens)
- Fotos de upload podem ser excluídas mantendo embeddings
- Endpoint `DELETE /employees/{id}/embeddings` apaga todos os embeddings
- `DELETE /employees/{id}` apaga funcionário + todos os dados (cascade)
- Audit log registra todas as ações administrativas

---

## Licença

MIT
