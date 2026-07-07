# SEED: seed2.0

> seed-format: 2.0 · **generative · LLM-agnóstico · Windows-native**

> **Você é um agente de IA lendo esta seed.** Esta é uma seed GENERATIVA v2.0 — evolução do
> mypeople original, projetada para rodar **NATIVAMENTE no Windows** (sem WSL2), ser
> **LLM-AGNÓSTICA** (Claude, GPT, Gemini, Llama, qualquer LLM com API), e incluir um
> **FRAMEWORK DE INSTALAÇÃO** tipo Reversa com **protocolo de detecção de nível do usuário**.
>
> **Você GERA** o runtime seed2.0 a partir desta spec com seu próprio raciocínio, instala no host,
> e roda **`## Verify`** — um harness de acceptance self-contained cujo **exit code é a verdade**.
> Em todos os gates verdes imprima `SEED_RESULT=DONE`; em um blocker imprima
> `BLOCKED_REASON=<motivo curto>` e pare.
>
> **Diferenças do mypeople original:**
> - **Windows-native**: Python + PowerShell (sem dependência de tmux/ttyd/Linux/tailscale)
> - **LLM-agnóstico**: qualquer LLM com API HTTP (não apenas Claude)
> - **Framework Reversa**: instalação interativa guiada com fallbacks
> - **Protocolo de nível**: detecta expertise do usuário e adapta UX
> - **Zero dependências externas**: tudo em Python stdlib + PowerShell

---

## 1. Propósito e Modelo Mental

Seed2.0 é um runtime leve para orquestrar **agentes LLM** como uma equipe, através de uma
**HTTP queue**, com **web HUD** e **TODO board** como portas de entrada do humano.

**Diferencial fundamental:** qualquer LLM pode ser o backend — Claude, GPT-4, Gemini, Llama,
Mistral, ou qualquer modelo com API HTTP compatível.

### Modelo Mental — 4 partes:

1. **O Boss** (`main:Boss`): agente LLM longo que possui o board, planeja e despacha workers.
   Sempre exatamente 1 ativo (supervisor garante).

2. **O HUD** (`:9900/dashboard`): página web listando agentes vivos/mortos, resumos, e link
   de attach para terminal ao vivo.

3. **O TODO Board** (`:9933/`): humano adiciona prioridades; adicionar uma pinga o Boss.

4. **A Queue** (`:9900`): espinha dorsal. Queue-server mantém registry + task bus; cada host
   roda um queue-client que heartbeats, registra agentes e relay tasks.

### Fluxo do Humano:
```
TODO Board → adiciona task → Boss é pingado → watch Boss/trabalho no HUD →
clique no link ATTACH → terminal ao vivo do agente
```

---

## 2. Abordagem Técnica (Stack, Pré-requisitos, Restrições)

### Stack (Windows-Native)
- **Python 3.10+** (stdlib apenas — `http.server`, `json`, `subprocess`, `threading`, `urllib`)
- **PowerShell 5.1+** (para gerenciamento de processos, portas, firewall)
- **Navegador web** (para HUD/TODO/terminal)
- **NENHUM pip install** — apenas stdlib
- **NENHUMA dependência de WSL2/Docker/Linux/tmux/ttyd/tailscale**

### Terminal (sem tmux/ttyd)
- **WebSocket terminal** usando `websockets` (ou stdlib `http.server` + `websocket`)
- **xterm.js** no frontend para renderização do terminal no navegador
- Cada agente roda em seu próprio processo Python com pseudo-terminal

### Portas (fixas)
- Queue-server: `9900`
- TODO app: `9933`
- Terminal web: `7681`

### Diretório de Instalação
- `%USERPROFILE%\seed2.0\` (padrão) ou `%SEED2_INSTALL_DIR%`
- Layout: `bin\`, `run\`, `status\`, `todos\`, `plugins\`, `terminal\`

### Backend LLM (configurável)
```yaml
# ~/.config/seed2.0/llm.yaml
default_backend: "openai"  # claude | openai | gemini | ollama | custom

backends:
  openai:
    api_url: "https://api.openai.com/v1/chat/completions"
    api_key: "${OPENAI_API_KEY}"
    model: "gpt-4-turbo"
    max_tokens: 4096
    
  claude:
    api_url: "https://api.anthropic.com/v1/messages"
    api_key: "${ANTHROPIC_API_KEY}"
    model: "claude-sonnet-4-20250514"
    max_tokens: 4096
    
  gemini:
    api_url: "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    api_key: "${GOOGLE_API_KEY}"
    model: "gemini-2.0-flash"
    
  ollama:
    api_url: "http://localhost:11434/api/generate"
    model: "llama3"
    
  custom:
    api_url: "${CUSTOM_LLM_URL}"
    api_key: "${CUSTOM_LLM_KEY}"
    model: "${CUSTOM_LLM_MODEL}"
```

---

## 3. Arquitetura e Modelo de Dados

### Agent ID (formato)
```
<host>/<session>:<tab>
```
Exemplo: `DESKTOP-ABC/main:Boss`, `DESKTOP-ABC/main:eng-1`

Mapeamento para processos Windows:
- **Session** = grupo de processos
- **Tab** = processo LLM individual

### Registry (em memória, no queue-server)
Cada registro de agente:
```json
{
  "agent_id": "DESKTOP-ABC/main:Boss",
  "host": "DESKTOP-ABC",
  "session": "main",
  "tab": "Boss",
  "backend": "openai",
  "state": "alive|dead",
  "boss_id": null,
  "summary": "Boss agent initialized",
  "ts": 1234567890,
  "pid": 12345,
  "spawn_cmd": "python agent.py --backend openai --model gpt-4-turbo",
  "revive_cmd": "mp revive DESKTOP-ABC/main:Boss",
  "attach_url": "http://localhost:7681/?agent=main:Boss"
}
```

### Status Files
`status\mc-<sess>\<tab>.json`:
```json
{
  "status": "starting|working|idle|blocked",
  "summary": "Analyzing task #42",
  "timestamp": 1234567890,
  "session_id": "main",
  "boss_id": null,
  "backend": "openai",
  "state": "alive"
}
```

### TODO Board Store
`todos\todos.json`:
```json
{
  "version": 2,
  "order": ["task-1", "task-2"],
  "pinSeq": 0,
  "tasks": {
    "task-1": {
      "id": "task-1",
      "text": "Implement feature X",
      "state": "needs_brainstorm|working|review|done|blocked|cancelled|recurring",
      "assignee": "DESKTOP-ABC/main:eng-1",
      "pinned": false,
      "pinRank": null,
      "doneCondition": "All tests passing",
      "workToDone": false,
      "comments": [
        {
          "id": "c1",
          "by": "CEO",
          "body": "Please prioritize",
          "ts": 1234567890
        }
      ],
      "proofs": [
        {
          "kind": "image|video|link|text",
          "url": "https://...",
          "body": "",
          "ts": 1234567890
        }
      ],
      "unread": 1,
      "verified": false,
      "pingsToBoss": 0
    }
  }
}
```

### Board Backup
- `todos\todos.json.bak.<epoch>` — rolling backup (mantém últimos ~20)
- `todos\todos.json.SUSPECT.<epoch>` — quando shrink >50% detectado

---

## 4. Protocolos de Comunicação

### Queue Server HTTP API (bind `0.0.0.0:9900`)

**Headers de autenticação:**
- `X-Queue-Secret: <QUEUE_SECRET>` (para endpoints protegidos)
- Cookie `mp_session=<random>` (para browser, mintado no page GET)

**Endpoints públicos:**
- `GET /health` → `{"status":"ok","uptime":N,"build":"<mtime>"}`
- `GET /` → TODO board HTML (seta cookie de sessão)
- `GET /dashboard` → HUD HTML (seta cookie de sessão)
- `GET /terminal` → Terminal web HTML
- `GET /favicon.ico` → 204 (nunca 404)

**Endpoints protegidos:**
- `GET /clients` → array de clientes conectados
- `GET /agents` → array de agentes (HUD source of truth) — CADA ROW deve ter `spawn_cmd` e `revive_cmd`
- `GET /roster` → array de engenheiros retired/known
- `POST /agents/register` `{agent_id, backend, state, boss_id}`
- `POST /agents/unregister` `{agent_id}`
- `POST /heartbeat` `{hostname, attach_base, state, agents[]}`
- `POST /task/submit` `{type(send|peek|kill|spawn|answer|revive), target_agent, payload}` → `{task_id}`
- `GET /task/poll?hostname=<h>` → array de tasks pendentes (ARRAY, não single task)
- `POST /task/result` `{task_id, ok, result}`
- `POST /revive` `{agent_id}` — limpa flag retired

**TODO Board API (`:9933`):**
- `GET /todo/board` → board JSON
- `POST /todo/update` ops: `add {text}`, `del {id}`, `set {id, text|doneCondition|state|done|assignee}`, `pin {id}`, `unpin {id}`
- `POST /todo/comment {task_id, by, body}`
- `POST /todo/status {task_id, state}`
- `POST /todo/proof {task_id, kind, url|body}` (kind ∈ image|video|link|text)
- `GET /todo/attach?agent=<agent_id>` → `{ok, target, base}`
- `GET /todo/wall` → tiles JSON (para Terminal Wall)

### LLM Backend Adapter (interface unificada)

```python
class LLMAdapter:
    """Interface unificada para qualquer LLM backend"""
    
    def __init__(self, config: dict):
        self.api_url = config['api_url']
        self.api_key = config.get('api_key')
        self.model = config['model']
    
    def chat(self, messages: list, **kwargs) -> str:
        """Envia mensagens e retorna resposta"""
        raise NotImplementedError
    
    def stream(self, messages: list, **kwargs):
        """Stream de resposta (opcional)"""
        raise NotImplementedError
```

### Adapters Implementados

1. **OpenAIAdapter** (GPT-4, GPT-4-turbo, GPT-3.5)
2. **ClaudeAdapter** (Claude 3.5 Sonnet, Claude 3 Opus)
3. **GeminiAdapter** (Gemini 2.0, Gemini 1.5)
4. **OllamaAdapter** (Llama, Mistral, local)
5. **CustomAdapter** (qualquer API HTTP compatível)

---

## 5. Contratos Hard-Won (battle-hardened — cada um foi um bug real)

### 5.1 Queue-client deve estar no PATH
O TODO server faz ping no Boss via `mp send`. Se `mp` não estiver no PATH, o ping falha silenciosamente.

**Solução Windows:**
```powershell
[Environment]::SetEnvironmentVariable("PATH", $env:PATH + ";$env:SEED2_INSTALL_DIR\bin", "User")
```

### 5.2 ATTACH button deve abrir endereço acessível do CLIENTE
Nunca usar `127.0.0.1`/`localhost` em URLs de attach. O host deve ser derivado de `window.location.hostname`.

**Solução:** HUD deriva host client-side:
```javascript
const host = window.location.hostname;
const attachUrl = `${location.protocol}//${host}:7681/?agent=${agentId}`;
```

**3 LAYERS obrigatórias:**
- LAYER (a): heartbeat `attach_base` derivado do IP real da máquina (não `127.0.0.1`)
- LAYER (b): `/agents` junta `attach_base` do cliente ownership + emite `attach_url`
- LAYER (c): dashboard.html usa `window.location.hostname` para agentes same-node

### 5.3 Boss supervisor — sempre exatamente 1 Boss ativo
Loop de supervisor que verifica a cada 15s se `main:Boss` existe; se ausente, respawnna.

**Windows:** PowerShell job:
```powershell
while ($true) {
    $boss = Get-Process python | Where-Object { $_.CommandLine -match "main:Boss" }
    if (-not $boss) {
        & "$env:SEED2_INSTALL_DIR\bin\mp.ps1" spawn "$env:COMPUTERNAME/main:Boss" --master
    }
    Start-Sleep -Seconds 15
}
```

### 5.4 LLM API key deve ser por instância
Nunca copiar tokens entre instâncias. Cada node tem suas próprias credenciais.

### 5.5 First-run config é PRÉ-REQUISITO do OPERADOR
Não pedir ao agente para suprimir diálogos de segurança. O operador configura ANTES.

### 5.6 Terminal via WebSocket (sem tmux/ttyd)
Usar **WebSocket + xterm.js** para acesso ao terminal via navegador.

### 5.7 Daemons são detached + pid-tracked + restartável
Usar PowerShell jobs com pidfile para cada daemon.

### 5.8 Heartbeat-based liveness + self-healing registry
Clients re-anunciam agentes a cada heartbeat. Server reap agents after `QUEUE_DEAD_AFTER`.

### 5.9 UTF-8 everywhere
```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = "utf-8"
```

### 5.10 Runtime data isolation
Dados em `%SEED2_INSTALL_DIR%` — nunca em árvore git-tracked.

### 5.11 Runtime data isolation + defensive board backup
- `save()` é atômico (write .tmp + os.replace)
- Rolling backup `todos.json.bak.<epoch>` (mantém últimos ~20)
- Catastrophic shrink guard: se <50% tasks → escreve `*.SUSPECT.*` em vez de sobrescrever

### 5.12 QUEUE_SECRET MUST NEVER reach the browser
- Cookie de sessão é mintado no page GET (httpOnly)
- Secret fica server-side only
- `Set-Cookie` header obrigatório em `GET /` e `GET /dashboard`

### 5.13 Serve `/favicon.ico`
Browsers auto-request `/favicon.ico`; se 404 → console error → falha.

---

## 6. Protocolo de Detecção de Nível do Usuário

### Níveis
| Nível | Descrição | Interações | Idioma |
|-------|-----------|------------|--------|
| **L0_beginner** | Nunca usou terminal/programação | Wizard guiado completo | pt-br simples |
| **L1_intermediate** | Usa terminal básico | Comandos + confirmação | pt-br com explicações |
| **L2_advanced** | Desenvolvedor | Wizard rápido | técnico direto |
| **L3_expert** | Dev senior | Silent install | mínimo |

### Como Detectar

O **installer wizard** faz perguntas progressivas:

1. **Pergunta 1:** "Você já instalou algum software via terminal?"
   - Não → L0
   - Sim → Pergunta 2

2. **Pergunta 2:** "Você sabe o que é uma API key?"
   - Não → L1
   - Sim → Pergunta 3

3. **Pergunta 3:** "Você já editou arquivos de config manualmente?"
   - Não → L2
   - Sim → L3

### Onde Persistir
`~/.config/seed2.0/user-profile.json`:
```json
{
  "level": "L2_advanced",
  "name": "Hicaro_Seed",
  "preferred_language": "pt-br",
  "llm_backend": "openai",
  "skip_confirmations": false,
  "wizard_completed": true
}
```

---

## 7. Framework de Instalação (tipo Reversa)

### Interface de Instalação

```bash
# Instalação interativa
python seed2.0-installer.py

# Instalação silenciosa (para L3/experts)
python seed2.0-installer.py --silent --backend openai --api-key sk-xxx
```

### Passos do Installer

1. Detectar nível do usuário
2. Coletar informações
3. Verificar pré-requisitos
4. Instalar componentes
5. Configurar LLM backend
6. Iniciar serviços
7. Verificar instalação
8. Mostrar resumo

### Componentes Instalados

1. **Python 3.10+** (se não presente, baixa installer)
2. **Queue Server** (`bin\queue-server.py`)
3. **Queue Client** (`bin\queue-client.py`)
4. **CLI mp** (`bin\mp.ps1`)
5. **TODO Server** (`bin\todo-server.py`)
6. **HUD Dashboard** (`bin\dashboard.html`)
7. **Terminal Server** (`bin\terminal-server.py`)
8. **Supervisor** (`bin\supervisor.ps1`)
9. **LLM Adapters** (`bin\llm\`)

---

## 8. Interface Web (HUD + TODO)

### Design System

**Tema:** Dark product-UI (audit/terminal aesthetic)

**Cores (EXATAS):**
```css
--midnight: #01000A;
--volt: #D5EF8A;
--grove: #5e7a5e;
--iris: #C4BFFF;
--dark-bg: #111110;
--text-dark: #F0F0E8;
--muted-dark: rgba(240,240,232,0.45);
--surface: rgba(255,255,255,0.05);
--surface2: rgba(255,255,255,0.08);
--border: rgba(255,255,255,0.09);
--border2: rgba(255,255,255,0.15);
--volt-dim: rgba(213,239,138,0.15);
--volt-glow: rgba(213,239,138,0.25);
--success: #34c759;
--danger: #ff3b30;
--warning: #febc2e;
--info: #5ac8fa;
```

**Fontes:**
```css
--serif: 'Instrument Serif', Georgia, serif;
--sans: 'DM Sans', system-ui, sans-serif;
--mono: 'DM Mono', 'SF Mono', monospace;
```

### HUD (`/dashboard`)

- Título: **"Seed2.0 - HUD"** (browser tab = "Seed2.0 - HUD")
- Tabela de agentes: AGENT_ID, STATE, BACKEND, BOSS, SUMMARY, **SPAWN CMD**, ATTACH
- Tabela de retired engineers com Revive + spawn_cmd + revive_cmd
- Link para TODO: `href="/"` (relativo, nunca hardcoded)
- Auto-refresh a cada 3s
- **Status badge** por agente: working=amber, idle=muted, blocked=red, ready=green

### TODO Board (`/`)

- Título visível: **"Priorities"** (browser tab = "Seed2.0 - Priorities")
- Logo `.mark`: quadrado Volt com "P" em Grove
- Meta line: "Boss source-of-truth · Seed2.0 · HUD ↗" (HUD link em Volt)
- Input para adicionar task (placeholder: "Add a priority and hit Enter...")
- Botão "Add" ao lado do input
- **Stat pills**: done, open, total
- **Live pill**: dot verde + "live"
- **Clock**: horário atual atualizado
- **View bar**: chips multi-select (needs_brainstorm, working, review, blocked, done, cancelled)
- **View buttons**: all, hide done, only done, unread, recurring
- **Cards**: título, state badge, assignee (link se agente), unread badge, boss ping, pin star
- **Pin star**: separado do done control, ilimitado
- **One-click DONE**: `.check` toggle no card (38x38px, borda, verde quando done com ✓)
- **Modal**: width ~88vw, height ~88vh
  - Thread de comments com avatar + bubble
  - Composer para comentar (18px font)
  - Jump-to-latest (↓ flutuante)
  - Delete task control (perigoso, com confirmação)
  - Proofs inline na ordem de postagem
  - Timestamps relativos ("5m ago")
  - `body.overflow:hidden` quando modal aberto
  - Scroll preservado em polls
- **Filtros persistem** em localStorage
- **Auto-reload** quando nova versão chega (via /health build token)
- **Cache-Control: no-cache** em todas as pages HTML

### Cross-Navigation
- TODO → HUD: `href="/dashboard"` (relativo)
- HUD → TODO: `href="/"` (relativo)
- **Ambas portas servem ambas rotas** (reverse-proxy interno)

---

## 9. Boss Role & Supervisor

### boss-SEED2.md (doutrina gerada)

O Boss deve:
1. **Plan-gate** — sem execução sem plano + verify
2. **Loop autônomo** — manter equipe trabalhando do TODO board
3. **Fire-and-forget** via queue (`mp`), nunca raw process
4. **Board é source of truth**
5. **Qualquer LLM pode ser backend**
6. **Front-load quickstart operacional** — `mp` cheat-sheet, fluxo de mensagens, padrões de resposta

### Quickstart Operacional (em boss-SEED2.md)

```bash
# Comandos mp
mp send <agent_id> "<msg>"         # entregar+submeter mensagem
mp peek <agent_id>                 # ler pane ao vivo
mp spawn <host>/main:eng-N --boss <your_id>  # novo engenheiro
mp answer <agent_id> <N>           # selecionar opção
mp revive <agent_id>               # un-retire
mp status                          # listar agentes
```

### Fluxo de Comunicação
1. CEO adiciona task ou comenta no TODO board
2. Server pinga Boss via `mp send`
3. Boss lê task/comentário
4. Boss decide: responder direto ou delegar
5. Para delegar: `mp spawn` + `mp send`
6. Engenheiro posta resultado como `/todo/comment`
7. Comentário pinga Boss → próximo round

### One question per turn — nunca batch
Engenheiros perguntam/postam **UMA mensagem**, esperam resposta, depois a próxima.

---

## 10. Inputs (Interview)

| Nome | Requerido | Default | Detect | Satisfação |
|------|-----------|---------|--------|------------|
| Python 3.10+ | sim | — | `python --version` | Installer baixa se ausente |
| API Key LLM | sim | — | env/config | Installer pede |
| Queue Secret | não | auto-gen | `grep` queue.env | Installer gera |
| Install Dir | não | `%USERPROFILE%\seed2.0` | — | — |
| Host ID | não | `$env:COMPUTERNAME` | — | — |
| LLM Backend | não | openai | config | Installer pergunta |

---

## 11. Componentes (o que você gera — sem source pré-baked)

1. `bin\queue-server.py` — HTTP queue + registry + HUD + reverse-proxy
2. `bin\queue-client.py` — heartbeat + task relay + roster
3. `bin\mp.ps1` — CLI (status, spawn, send, peek, kill, answer, revive)
4. `bin\todo-server.py` — TODO board API + Boss ping + Nightwatch fanout
5. `bin\todos.html` — TODO board page (GENERATED from §7 tokens)
6. `bin\dashboard.html` — HUD page (GENERATED from §7 tokens)
7. `bin\terminal-server.py` — WebSocket terminal + xterm.js
8. `bin\supervisor.ps1` — Boss + daemons supervisor
9. `bin\llm\adapters.py` — LLM backend adapters
10. `bin\agent.py` — agente LLM genérico (qualquer backend)
11. `boss-seed2.md` — doutrina do Boss
12. `verify\verify.ps1` — harness de verificação
13. `verify\verify-browser.js` — harness de verificação browser (Playwright)

---

## 12. Steps — Generate & Run

0. **Interview** (§10) — detectar nível, coletar config
1. **Layout** — criar diretórios, escrever configs
2. **Generate** — gerar todos os componentes da §11
3. **Configure LLM** — escrever `llm.yaml` com API keys
4. **Start daemons** — queue-server, queue-client, todo-server, terminal-server
5. **Spawn Boss** — `mp spawn main:Boss --master`
6. **Start Supervisor** — PowerShell job para manter Boss vivo
7. **Verify** — rodar harness de verificação
8. **Done** — mostrar resumo, URLs de acesso

---

## 13. Done (observável)

- `curl :9900/health` retorna 200
- `:9900/dashboard` e `:9933/` servem 200
- `mp status` mostra `main:Boss [alive]`
- Adicionar task no TODO pinga o Boss
- Matar Boss → supervisor respawna
- ATTACH link abre terminal do agente
- Ambas páginas PLOW identity e cross-link
- Qualquer LLM configurado responde

---

## 14. Verify (acceptance harness — exit code = truth)

Script `verify\verify.ps1` + `verify\verify-browser.js` que:
1. Verifica health endpoint
2. Verifica Boss alive no HUD
3. Testa criação de task
4. Testa ping no Boss
5. Testa attach link
6. Testa supervisor (kill + respawn)
7. Verifica zero console errors
8. Testa cross-nav (HUD↔TODO)
9. Testa LLM backend
10. Testa multi-backend
11. Testa user level wizard
12. Testa pin/unpin
13. Testa delete task
14. Testa state transitions
15. Exit 0 = Done, exit 1 = FAILED

---

## 15. Verification Journeys (gates — ALL must pass)

1. **Install one-shot** — fresh node instala sem fixes manuais
2. **Boss in HUD** — Boss aparece alive, summary com keywords
2b. **Steady-state hold** — +10 e +30 min, tudo ainda vivo
3. **Board → Boss ping** — task cria pinga Boss
3b. **Agent completion → Boss notification** — Stop hook entrega notificação
4. **Supervisor resurrection** — kill Boss → supervisor volta
5. **TODO add-task round-trips** — task aparece no board
6. **Cross-nav** — HUD↔TODO links funcionam
7. **Click-to-terminal** — attach abre terminal
8. **Attach opens LIVE pane** — terminal funcional
9. **PLOW identity** — Volt + fontes corretas
9a. **Wordmark/titles** — "Priorities" visível, tab title correto
9b. **Status badge displays** — working/idle refletido
9c. **Exact palette** — CSS tokens exatos
9d. **No proof-attach UI** — sem file picker
9e. **One-click DONE** — .check toggle funcional
10. **Reachable from human** — funciona fora de localhost
14. **Generative UI fidelity** — PLOW tokens + sem animações
15. **Delete task** — remove do board
16. **Inline edit** — edita campos
17. **State enum** — needs_brainstorm|working|review|done|blocked|cancelled|recurring
18. **Done toggle** — set{done} funciona
19. **needs_brainstorm → working sem gate**
20. **Brainstorm gate REMOVIDO** — sem /todo/brainstorm
21. **Unread count** — incrementa em comentários de outros
22. **Proofs** — image/video/link/text com classificação server-side
23. **NO subtasks/dependencies** — removido
24. **Verified badge** — aparece quando verified=true
25. **Retired + revive** — funciona
25a. **Spawn/revive command visible** — spawn_cmd e revive_cmd no HUD
25b. **Runtime data isolation** — board backup rolling
25c. **Git-tracked board export** — exportação + restore
27. **Attach links resolve** — host real, nunca placeholder
29. **Clean minimalist** — zero animações
30. **NO secret in browser** — SESSION_SECRET não aparece no HTML
31. **Browser-QA pass** — zero errors, add-task funciona
32. **FULL E2E comms loop** — joke protocol completo
33. **Hot reload** — sem refresh manual
34. **Live-reload preserves focus** — caret não reset
35. **Folder-trust self-handled** — produto funciona em máquina vanilla
36. **Nested spawn não disconnecta**
37. **Pinning** — WhatsApp-starred, ordem insertion, sem cap
38. **Jump-to-latest** — botão ↓ funcional
45. **View-filter toolbar** — all/hide done/only done/unread/recurring
46. **Visual-fidelity** — noise overlay, avatar+bubble, relative timestamps
47. **ATTACH button client-reachable** — 3 layers, sem 127.0.0.1
48. **Boss acts on message #1** — zero ramp-up
49. **External browser user-journey suite** — Playwright WebKit

---

## 16. Windows-Specific Considerations

### Portas
```powershell
New-NetFirewallRule -DisplayName "Seed2.0" -Direction Inbound -LocalPort 9900,9933,7681 -Protocol TCP -Action Allow
```

### Processos
- `Start-Process -WindowStyle Hidden` para daemons
- Pidfiles em `%SEED2_INSTALL_DIR%\run\`
- `Get-Process` para monitoramento

### Paths
- `Join-Path` para path construction
- `~/.config/seed2.0/` para configs

### Encoding
```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = "utf-8"
```

---

## 17. Migration Path (do mypeople original)

1. **Backup** do board atual (`todos/board.v2.json`)
2. **Export** de agentes registrados
3. **Install** Seed2.0
4. **Import** de dados legados (opcional)
5. **Verify** que tudo funciona

---

## 18. Extensibilidade

### Novos Backends LLM
```yaml
backends:
  my-custom-llm:
    api_url: "https://my-api.com/v1/chat"
    api_key: "${MY_KEY}"
    model: "my-model"
```

### Novos Comandos CLI
Adicionar em `mp.ps1`:
```powershell
function Invoke-MyCommand {
    param($AgentId, $Params)
    # Lógica do comando
}
```

### Webhooks
```bash
WEBHOOK_URL=https://my-webhook.com/notify
WEBHOOK_EVENTS=task_created,task_completed,agent_died
```

---

## 19. Troubleshooting

### Boss não aparece no HUD
```powershell
mp status
Get-Content "$env:SEED2_INSTALL_DIR\run\boss.log" -Tail 50
mp kill main:Boss
mp spawn main:Boss --master
```

### Porta já em uso
```powershell
Get-NetTCPConnection -LocalPort 9900
Stop-Process -Id <PID>
```

### LLM não responde
```powershell
curl -H "Authorization: Bearer $env:OPENAI_API_KEY" https://api.openai.com/v1/models
cat "$env:USERPROFILE\.config\seed2.0\llm.yaml"
```

---

## 20. Failure Modes (host quirks)

- **add-task nunca alcança Boss** → `mp` não está no PATH (§5.1)
- **HUD attach link morto** → `attach_base` é IP de container/LAN (§5.2)
- **Sem Boss no HUD após Verify verde** → cleanup matou Boss master (§5.3)
- **Agente spawned trava** → dialog de first-run (§5.5)
- **Terminal não funciona** → WebSocket server não iniciou (§5.6)
- **Self-install mata seu próprio driver** → daemon stop preventivo (§5.8)

---

## 21. Convergence Notes

- **Você escreve todos os componentes em uma passagem → interop por construção**
- **Contratos de §5 são inegociáveis** — cada um foi um bug real
- **Verify contra valores de §, nunca app de referência** (§14)
- **Fique no escopo (§9)** — stub superfícies fora do escopo

---

## A. UI — GENERATED from spec (truly generative)

**Sem componentes pinned/pasted.** Você GERA `bin/todos.html` e `bin/dashboard.html` dos **design tokens** (§8) + layout natural + contratos de feature comportamentais (§A.2).

**Browser auth — SERVER-SIDE ONLY, nunca embeda secret (§5.12).**

### A.1 Terminal Server (gerado)
- WebSocket server na porta 7681
- xterm.js no frontend
- Cada conexão = nova sessão de terminal
- Suporte a resize

### A.2 UI Feature Contracts — todo gate obrigatório

**TODO (`:9933`):**

| # | Feature | Contrato | Gate |
|---|---------|----------|------|
| F1 | add task (Enter) | `update{op:add,text}` → needs_brainstorm | J3 |
| F2 | delete task | `update{op:del,id}` | J15 |
| F3 | inline edit | `update{op:set,id,text|doneCondition|assignee}` | J16 |
| F4 | state change | `set{state}` enum completo | J17 |
| F5 | done toggle | `set{done:true}` | J18 |
| F6 | needs_brainstorm → working sem gate | ok | J19 |
| F8 | comment thread | `/todo/comment` | J5 |
| F9 | unread badge | server incrementa | J21 |
| F10 | proofs | `/todo/proof` com classificação | J22 |
| F14 | board→Boss ping | em add E comment | J3+J32 |
| F15 | cross-nav HUD ↗ | href relativo | J6 |
| F23 | LIVE hot-reload | poll ≤3s | J33 |
| F25 | poll preserva focus | caret não reset | J34 |

**HUD (`:9900`):**

| # | Feature | Contrato | Gate |
|---|---------|----------|------|
| F20 | agents table | `/agents` com campos completos | J8 |
| F21 | retired + revive | `/roster` + `/revive` | J25 |
| F22 | cross-nav TODO ↗ | href relativo | J6 |
| F23 | PIN tasks | pin/unpin ilimitado | J37 |
| F24 | jump-to-latest | botão ↓ | J38 |

---

**FIM DA SEED — Seed2.0**
