#!/usr/bin/env python3
"""
Seed2.0 Queue Server — HTTP queue + registry + HUD
Windows-Native, LLM-agnóstico
"""

import os
import sys
import json
import time
import secrets
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from datetime import datetime
from typing import Dict, Any, List, Optional

# Windows UTF-8 encoding fix
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')
    os.environ['PYTHONIOENCODING'] = 'utf-8'

# ============================================================
# Configuration
# ============================================================
HOST = "0.0.0.0"
PORT = int(os.environ.get("SEED2_PORT_QUEUE", 9900))
QUEUE_SECRET = os.environ.get("SEED2_QUEUE_SECRET", secrets.token_urlsafe(32))
HOST_ID = os.environ.get("SEED2_HOST_ID", os.environ.get("COMPUTERNAME", "unknown"))
INSTALL_DIR = os.environ.get("SEED2_INSTALL_DIR", os.path.join(os.environ.get("USERPROFILE", ""), "seed2.0"))

# ============================================================
# Registry (in-memory)
# ============================================================
class Registry:
    """Registry de clientes e agentes"""
    
    def __init__(self):
        self.clients: Dict[str, Dict[str, Any]] = {}
        self.agents: Dict[str, Dict[str, Any]] = {}
        self.lock = threading.Lock()
    
    def register_client(self, hostname: str, data: Dict[str, Any]):
        """Registra ou atualiza cliente"""
        with self.lock:
            self.clients[hostname] = {
                **data,
                "last_seen": time.time()
            }
    
    def register_agent(self, agent_id: str, data: Dict[str, Any]):
        """Registra ou atualiza agente"""
        with self.lock:
            self.agents[agent_id] = {
                **data,
                "last_seen": time.time()
            }
    
    def unregister_agent(self, agent_id: str):
        """Remove agente"""
        with self.lock:
            if agent_id in self.agents:
                del self.agents[agent_id]
    
    def heartbeat(self, hostname: str, agents: List[Dict[str, Any]], data: Dict[str, Any]):
        """Processa heartbeat de um cliente"""
        with self.lock:
            # Registrar/atualizar cliente
            self.clients[hostname] = {
                **data,
                "last_seen": time.time()
            }
            
            # Registrar agentes
            for agent in agents:
                agent_id = agent.get("agent_id")
                if agent_id:
                    self.agents[agent_id] = {
                        **agent,
                        "last_seen": time.time()
                    }
    
    def reap_stale(self, timeout: float = 60.0):
        """Remove clientes e agentes stale"""
        now = time.time()
        with self.lock:
            # Remover clientes stale
            stale_clients = [
                h for h, c in self.clients.items()
                if now - c.get("last_seen", 0) > timeout
            ]
            for h in stale_clients:
                del self.clients[h]
            
            # Remover agentes stale
            stale_agents = [
                a for a, ag in self.agents.items()
                if now - ag.get("last_seen", 0) > timeout
            ]
            for a in stale_agents:
                del self.agents[a]
    
    def get_clients(self) -> List[Dict[str, Any]]:
        """Retorna lista de clientes"""
        return list(self.clients.values())
    
    def get_agents(self) -> List[Dict[str, Any]]:
        """Retorna lista de agentes"""
        return list(self.agents.values())
    
    def get_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Retorna agente específico"""
        return self.agents.get(agent_id)


# ============================================================
# Task Queue
# ============================================================
class TaskQueue:
    """Fila de tarefas"""
    
    def __init__(self):
        self.tasks: Dict[str, Dict[str, Any]] = {}
        self.lock = threading.Lock()
        self.counter = 0
    
    def submit(self, task_type: str, target_agent: str, payload: Dict[str, Any]) -> str:
        """Submete nova task"""
        with self.lock:
            self.counter += 1
            task_id = f"task-{self.counter}-{int(time.time())}"
            
            self.tasks[task_id] = {
                "task_id": task_id,
                "type": task_type,
                "target_agent": target_agent,
                "payload": payload,
                "status": "pending",
                "created_at": time.time(),
                "delivered": False
            }
            
            return task_id
    
    def poll(self, hostname: str) -> List[Dict[str, Any]]:
        """Retorna tasks pendentes para um host"""
        with self.lock:
            pending = [
                t for t in self.tasks.values()
                if not t["delivered"] and t["target_agent"].startswith(f"{hostname}/")
            ]
            
            # Marcar como delivered
            for task in pending:
                task["delivered"] = True
            
            return pending
    
    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Retorna task específica"""
        return self.tasks.get(task_id)
    
    def complete_task(self, task_id: str, ok: bool, result: Any = None):
        """Marca task como completa"""
        with self.lock:
            if task_id in self.tasks:
                self.tasks[task_id]["status"] = "completed" if ok else "failed"
                self.tasks[task_id]["result"] = result
                self.tasks[task_id]["completed_at"] = time.time()


# ============================================================
# HTTP Handler
# ============================================================
class QueueHandler(BaseHTTPRequestHandler):
    """Handler HTTP para Queue Server"""
    
    registry = None  # Será definido pelo servidor
    task_queue = None
    session_tokens = set()
    
    def log_message(self, format, *args):
        """Suprime logs de request padrão"""
        pass
    
    def do_GET(self):
        """Handle GET requests"""
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        
        # Favicon (público, sem auth)
        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        
        # Dashboard HTML (público, seta cookie)
        if path == "/dashboard":
            self._serve_html("dashboard.html")
            return
        
        # TODO Board HTML (público, seta cookie)
        if path in ["/", "/todos"]:
            self._serve_html("todos.html")
            return
        
        # Terminal HTML (público)
        if path == "/terminal":
            self._serve_html("terminal.html")
            return
        
        # Health check (público)
        if path == "/health":
            self._send_json({
                "status": "ok",
                "uptime": int(time.time() - START_TIME),
                "build": str(int(os.path.getmtime(__file__)))
            })
            return
        
        # Endpoints protegidos
        if not self._check_auth():
            self._send_error(401, "Unauthorized")
            return
        
        # Clients
        if path == "/clients":
            self._send_json(self.registry.get_clients())
            return
        
        # Agents
        if path == "/agents":
            self._send_json(self.registry.get_agents())
            return
        
        # Roster (retired engineers)
        if path == "/roster":
            # Em uma implementação real, leria de arquivo
            self._send_json([])
            return
        
        # Task poll
        if path == "/task/poll":
            hostname = query.get("hostname", [HOST_ID])[0]
            tasks = self.task_queue.poll(hostname)
            self._send_json(tasks)
            return
        
        # Task status
        if path.startswith("/task/"):
            task_id = path.split("/")[-1]
            task = self.task_queue.get_task(task_id)
            if task:
                self._send_json(task)
            else:
                self._send_error(404, "Task not found")
            return
        
        # 404
        self._send_error(404, "Not found")
    
    def do_POST(self):
        """Handle POST requests"""
        parsed = urlparse(self.path)
        path = parsed.path
        
        # Ler body
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length) if content_length > 0 else b""
        
        try:
            data = json.loads(body) if body else {}
        except json.JSONDecodeError:
            self._send_error(400, "Invalid JSON")
            return
        
        # Auth check para endpoints protegidos
        if not self._check_auth():
            self._send_error(401, "Unauthorized")
            return
        
        # Register agent
        if path == "/agents/register":
            agent_id = data.get("agent_id")
            if agent_id:
                self.registry.register_agent(agent_id, data)
                self._send_json({"ok": True})
            else:
                self._send_error(400, "Missing agent_id")
            return
        
        # Unregister agent
        if path == "/agents/unregister":
            agent_id = data.get("agent_id")
            if agent_id:
                self.registry.unregister_agent(agent_id)
                self._send_json({"ok": True})
            else:
                self._send_error(400, "Missing agent_id")
            return
        
        # Heartbeat
        if path == "/heartbeat":
            hostname = data.get("hostname", HOST_ID)
            agents = data.get("agents", [])
            self.registry.heartbeat(hostname, agents, data)
            self._send_json({"ok": True})
            return
        
        # Task submit
        if path == "/task/submit":
            task_type = data.get("type")
            target_agent = data.get("target_agent")
            payload = data.get("payload", {})
            
            if task_type and target_agent:
                task_id = self.task_queue.submit(task_type, target_agent, payload)
                self._send_json({"task_id": task_id})
            else:
                self._send_error(400, "Missing type or target_agent")
            return
        
        # Task result
        if path == "/task/result":
            task_id = data.get("task_id")
            ok = data.get("ok", False)
            result = data.get("result")
            
            if task_id:
                self.task_queue.complete_task(task_id, ok, result)
                self._send_json({"ok": True})
            else:
                self._send_error(400, "Missing task_id")
            return
        
        # 404
        self._send_error(404, "Not found")
    
    def _check_auth(self) -> bool:
        """Verifica autenticação"""
        # Cookie de sessão
        cookie = self.headers.get("Cookie", "")
        if f"mp_session=" in cookie:
            for part in cookie.split(";"):
                if "mp_session=" in part:
                    token = part.split("=", 1)[1].strip()
                    if token in self.session_tokens:
                        return True
        
        # Header de secret
        secret = self.headers.get("X-Queue-Secret")
        if secret == QUEUE_SECRET:
            return True
        
        return False
    
    def _serve_html(self, filename: str):
        """Serve arquivo HTML"""
        html_dir = os.path.join(INSTALL_DIR, "bin")
        filepath = os.path.join(html_dir, filename)
        
        # Em uma implementação real, leria o arquivo
        # Por ora, serve HTML placeholder
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Seed2.0 - {filename.replace('.html', '').title()}</title>
    <meta charset="utf-8">
    <style>
        body {{ background: #111110; color: #F0F0E8; font-family: 'DM Sans', sans-serif; }}
        h1 {{ color: #D5EF8A; }}
    </style>
</head>
<body>
    <h1>Seed2.0 - {filename.replace('.html', '').title()}</h1>
    <p>Este é um placeholder. O HTML real será gerado pelo instalador.</p>
    <p><a href="/dashboard">HUD</a> | <a href="/">TODO</a></p>
</body>
</html>
"""
        
        # Set cookie
        token = secrets.token_urlsafe(32)
        self.session_tokens.add(token)
        
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Set-Cookie", f"mp_session={token}; HttpOnly; Path=/; SameSite=Lax")
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))
    
    def _send_json(self, data: Any):
        """Envia resposta JSON"""
        response = json.dumps(data, ensure_ascii=False)
        
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(response.encode("utf-8"))
    
    def _send_error(self, code: int, message: str):
        """Envia erro"""
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"error": message}).encode("utf-8"))


# ============================================================
# Reaper Thread
# ============================================================
def reaper_loop(registry: Registry, interval: float = 30.0):
    """Thread que reap clientes e agentes stale"""
    while True:
        time.sleep(interval)
        registry.reap_stale(timeout=60.0)


# ============================================================
# Main
# ============================================================
START_TIME = time.time()

def main():
    """Inicia Queue Server"""
    print(f"🚀 Seed2.0 Queue Server starting on {HOST}:{PORT}")
    print(f"   Host ID: {HOST_ID}")
    print(f"   Install dir: {INSTALL_DIR}")
    
    # Criar registry e task queue
    registry = Registry()
    task_queue = TaskQueue()
    
    # Injetar no handler
    QueueHandler.registry = registry
    QueueHandler.task_queue = task_queue
    
    # Iniciar reaper
    reaper = threading.Thread(target=reaper_loop, args=(registry,), daemon=True)
    reaper.start()
    
    # Iniciar servidor
    server = HTTPServer((HOST, PORT), QueueHandler)
    print(f"✅ Server running on http://{HOST}:{PORT}")
    print(f"   Dashboard: http://localhost:{PORT}/dashboard")
    print(f"   Health: http://localhost:{PORT}/health")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n⏹️  Server stopped")
        server.server_close()


if __name__ == "__main__":
    main()
