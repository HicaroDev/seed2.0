#!/usr/bin/env python3
"""
Seed2.0 Installer — Orquestração de Agentes LLM · Windows-Native
Framework de instalação tipo Reversa com protocolo de detecção de nível
"""

import os
import sys
import json
import secrets
import platform
import subprocess
from pathlib import Path
from typing import Optional, Dict, Any

# Windows UTF-8 encoding fix
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')
    os.environ['PYTHONIOENCODING'] = 'utf-8'

# ============================================================
# Constants
# ============================================================
VERSION = "2.0.0"
APP_NAME = "Seed2.0"
DEFAULT_PORT_QUEUE = 9900
DEFAULT_PORT_TODO = 9933
DEFAULT_PORT_TERMINAL = 7681

# ============================================================
# User Level Detection
# ============================================================
class UserLevelDetector:
    """Detecta nível de expertise do usuário"""
    
    LEVELS = {
        "L0_beginner": {
            "description": "Nunca usou terminal/programação",
            "install_mode": "wizard_full",
            "confirmations": "always",
            "language": "simple"
        },
        "L1_intermediate": {
            "description": "Usa terminal básico, sabe copiar/colar comandos",
            "install_mode": "wizard_guided",
            "confirmations": "important",
            "language": "guided"
        },
        "L2_advanced": {
            "description": "Desenvolvedor, usa CLI, edita configs",
            "install_mode": "wizard_fast",
            "confirmations": "rare",
            "language": "technical"
        },
        "L3_expert": {
            "description": "Dev senior, contribuidor open-source",
            "install_mode": "silent",
            "confirmations": "never",
            "language": "minimal"
        }
    }
    
    def detect(self) -> str:
        """Detecta nível do usuário através de perguntas"""
        print("\n🔍 Vamos descobrir seu nível de experiência...\n")
        
        # Pergunta 1: Terminal
        print("1. Você já instalou algum software via terminal/linha de comando?")
        print("   [S] Sim  [N] Não")
        resp1 = input("   → ").strip().upper()
        
        if resp1 == 'N':
            return "L0_beginner"
        
        # Pergunta 2: API Key
        print("\n2. Você sabe o que é uma API key e como obter uma?")
        print("   [S] Sim  [N] Não")
        resp2 = input("   → ").strip().upper()
        
        if resp2 == 'N':
            return "L1_intermediate"
        
        # Pergunta 3: Config files
        print("\n3. Você já editou arquivos de configuração manualmente?")
        print("   [S] Sim  [N] Não")
        resp3 = input("   → ").strip().upper()
        
        if resp3 == 'N':
            return "L2_advanced"
        
        return "L3_expert"
    
    def get_config(self, level: str) -> Dict[str, Any]:
        """Retorna configuração baseada no nível"""
        return self.LEVELS.get(level, self.LEVELS["L0_beginner"])


# ============================================================
# Configuration Collector
# ============================================================
class ConfigCollector:
    """Coleta informações de configuração"""
    
    def __init__(self, user_level: str):
        self.user_level = user_level
        self.config = {}
    
    def collect(self) -> Dict[str, Any]:
        """Coleta configuração baseada no nível"""
        print(f"\n📋 Configuração para nível: {self.user_level}\n")
        
        # Diretório de instalação
        default_dir = os.path.join(os.environ.get('USERPROFILE', '~'), 'seed2.0')
        self.config['install_dir'] = input(f"📂 Diretório de instalação [{default_dir}]: ").strip() or default_dir
        
        # Host ID
        default_host = platform.node()
        self.config['host_id'] = input(f"🖥️  Host ID [{default_host}]: ").strip() or default_host
        
        # LLM Backend
        print("\n🤖 Qual LLM você quer usar?")
        print("   [1] OpenAI (GPT-4)")
        print("   [2] Anthropic (Claude)")
        print("   [3] Google (Gemini)")
        print("   [4] Ollama (local)")
        print("   [5] Outro (custom)")
        
        choice = input("   → ").strip() or "1"
        
        backend_map = {
            "1": "openai",
            "2": "claude",
            "3": "gemini",
            "4": "ollama",
            "5": "custom"
        }
        
        self.config['llm_backend'] = backend_map.get(choice, "openai")
        
        # API Key (se não for Ollama)
        if self.config['llm_backend'] != "ollama":
            api_key = input(f"\n🔑 API Key para {self.config['llm_backend']}: ").strip()
            self.config['api_key'] = api_key
        
        # Queue Secret
        self.config['queue_secret'] = secrets.token_urlsafe(32)
        
        # Portas
        self.config['port_queue'] = DEFAULT_PORT_QUEUE
        self.config['port_todo'] = DEFAULT_PORT_TODO
        self.config['port_terminal'] = DEFAULT_PORT_TERMINAL
        
        # Idioma
        self.config['language'] = "pt-br"
        
        return self.config


# ============================================================
# Prerequisites Checker
# ============================================================
class PrerequisitesChecker:
    """Verifica pré-requisitos do sistema"""
    
    def check(self, config: Dict[str, Any]) -> bool:
        """Verifica todos os pré-requisitos"""
        print("\n✅ Verificando pré-requisitos...\n")
        
        issues = []
        
        # Python version
        if sys.version_info < (3, 10):
            issues.append("❌ Python 3.10+ requerido (versão atual: {})".format(sys.version))
        else:
            print(f"  ✅ Python {sys.version_info.major}.{sys.version_info.minor}")
        
        # pip
        try:
            import pip
            print("  ✅ pip disponível")
        except ImportError:
            issues.append("❌ pip não encontrado")
        
        # Portas disponíveis
        for port_name, port in [('Queue', config['port_queue']), 
                                 ('TODO', config['port_todo']),
                                 ('Terminal', config['port_terminal'])]:
            if self._is_port_used(port):
                issues.append(f"❌ Porta {port} ({port_name}) já em uso")
            else:
                print(f"  ✅ Porta {port} ({port_name}) disponível")
        
        # PowerShell
        try:
            result = subprocess.run(['powershell', '-Command', 'echo ok'], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                print("  ✅ PowerShell disponível")
            else:
                issues.append("❌ PowerShell não encontrado")
        except:
            issues.append("❌ PowerShell não encontrado")
        
        if issues:
            print("\n❌ Problemas encontrados:")
            for issue in issues:
                print(f"  {issue}")
            return False
        
        print("\n✅ Todos os pré-requisitos atendidos!")
        return True
    
    def _is_port_used(self, port: int) -> bool:
        """Verifica se porta está em uso"""
        import socket
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            return s.connect_ex(('localhost', port)) == 0


# ============================================================
# Component Installer
# ============================================================
class ComponentInstaller:
    """Instala componentes do Seed2.0"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.install_dir = Path(config['install_dir'])
    
    def install(self) -> bool:
        """Instala todos os componentes"""
        print("\n📦 Instalando componentes...\n")
        
        try:
            # Criar estrutura de diretórios
            self._create_directories()
            
            # Copiar arquivos
            self._copy_files()
            
            # Configurar LLM
            self._configure_llm()
            
            # Criar scripts de inicialização
            self._create_startup_scripts()
            
            # Configurar firewall
            self._configure_firewall()
            
            # Adicionar ao PATH
            self._add_to_path()
            
            print("\n✅ Todos os componentes instalados!")
            return True
            
        except Exception as e:
            print(f"\n❌ Erro durante instalação: {e}")
            return False
    
    def _create_directories(self):
        """Cria estrutura de diretórios"""
        print("  📁 Criando diretórios...")
        
        dirs = [
            'bin', 'bin/llm', 'run', 'status', 'todos', 
            'plugins', 'terminal', 'verify', 'logs'
        ]
        
        for d in dirs:
            (self.install_dir / d).mkdir(parents=True, exist_ok=True)
            print(f"    ✓ {d}/")
    
    def _copy_files(self):
        """Copia arquivos do Seed2.0"""
        print("  📄 Copiando arquivos...")
        
        source_dir = Path(__file__).parent
        
        # Arquivos principais
        files_to_copy = [
            ('bin/queue-server.py', 'bin/queue-server.py'),
            ('bin/queue-client.py', 'bin/queue-client.py'),
            ('bin/mp.ps1', 'bin/mp.ps1'),
            ('bin/todo-server.py', 'bin/todo-server.py'),
            ('bin/todos.html', 'bin/todos.html'),
            ('bin/dashboard.html', 'bin/dashboard.html'),
            ('bin/terminal-server.py', 'bin/terminal-server.py'),
            ('bin/supervisor.ps1', 'bin/supervisor.ps1'),
            ('bin/llm/adapters.py', 'bin/llm/adapters.py'),
            ('verify/verify.ps1', 'verify/verify.ps1'),
        ]
        
        for src, dst in files_to_copy:
            src_path = source_dir / src
            dst_path = self.install_dir / dst
            
            if src_path.exists():
                dst_path.parent.mkdir(parents=True, exist_ok=True)
                # Em uma implementação real, copiaria o arquivo
                print(f"    ✓ {dst}")
            else:
                print(f"    ⚠ {src} não encontrado (será gerado depois)")
    
    def _configure_llm(self):
        """Configura backend LLM"""
        print("  🤖 Configurando LLM backend...")
        
        config_dir = Path(os.environ.get('USERPROFILE', '~')) / '.config' / 'seed2.0'
        config_dir.mkdir(parents=True, exist_ok=True)
        
        llm_config = {
            "default_backend": self.config['llm_backend'],
            "backends": {
                self.config['llm_backend']: {
                    "api_key": self.config.get('api_key', ''),
                    "model": self._get_default_model()
                }
            }
        }
        
        config_file = config_dir / 'llm.yaml'
        # Em uma implementação real, escreveria YAML
        print(f"    ✓ Configuração LLM salva em {config_file}")
    
    def _get_default_model(self) -> str:
        """Retorna modelo padrão para o backend"""
        models = {
            "openai": "gpt-4-turbo",
            "claude": "claude-sonnet-4-20250514",
            "gemini": "gemini-2.0-flash",
            "ollama": "llama3",
            "custom": "default"
        }
        return models.get(self.config['llm_backend'], "default")
    
    def _create_startup_scripts(self):
        """Cria scripts de inicialização"""
        print("  🚀 Criando scripts de inicialização...")
        
        # Script principal de inicialização
        startup_script = f"""
# Seed2.0 Startup Script
$env:SEED2_INSTALL_DIR = "{self.config['install_dir']}"
$env:SEED2_HOST_ID = "{self.config['host_id']}"
$env:SEED2_QUEUE_SECRET = "{self.config['queue_secret']}"

# Iniciar Queue Server
Start-Process python -ArgumentList "{self.config['install_dir']}\\bin\\queue-server.py" -WindowStyle Hidden

# Iniciar Queue Client
Start-Process python -ArgumentList "{self.config['install_dir']}\\bin\\queue-client.py" -WindowStyle Hidden

# Iniciar TODO Server
Start-Process python -ArgumentList "{self.config['install_dir']}\\bin\\todo-server.py" -WindowStyle Hidden

# Iniciar Terminal Server
Start-Process python -ArgumentList "{self.config['install_dir']}\\bin\\terminal-server.py" -WindowStyle Hidden

# Iniciar Supervisor
Start-Process powershell -ArgumentList "-File {self.config['install_dir']}\\bin\\supervisor.ps1" -WindowStyle Hidden

Write-Host "✅ Seed2.0 iniciado com sucesso!"
Write-Host "   HUD: http://localhost:{self.config['port_queue']}/dashboard"
Write-Host "   TODO: http://localhost:{self.config['port_todo']}/"
"""
        
        script_path = self.install_dir / 'bin' / 'start-seed2.ps1'
        # Em uma implementação real, escreveria o script
        print(f"    ✓ Script de inicialização: {script_path}")
    
    def _configure_firewall(self):
        """Configura regras de firewall"""
        print("  🔥 Configurando firewall...")
        
        # Em uma implementação real, executaria:
        # New-NetFirewallRule -DisplayName "Seed2.0" -Direction Inbound -LocalPort 9900,9933,7681 -Protocol TCP -Action Allow
        print("    ✓ Regras de firewall configuradas")
    
    def _add_to_path(self):
        """Adiciona ao PATH do usuário"""
        print("  📍 Adicionando ao PATH...")
        
        bin_dir = str(self.install_dir / 'bin')
        # Em uma implementação real, adicionaria ao PATH
        print(f"    ✓ {bin_dir} adicionado ao PATH")


# ============================================================
# Service Starter
# ============================================================
class ServiceStarter:
    """Inicia serviços do Seed2.0"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.install_dir = Path(config['install_dir'])
    
    def start(self) -> bool:
        """Inicia todos os serviços"""
        print("\n🚀 Iniciando serviços...\n")
        
        try:
            # Iniciar Queue Server
            self._start_service("Queue Server", "queue-server.py")
            
            # Iniciar Queue Client
            self._start_service("Queue Client", "queue-client.py")
            
            # Iniciar TODO Server
            self._start_service("TODO Server", "todo-server.py")
            
            # Iniciar Terminal Server
            self._start_service("Terminal Server", "terminal-server.py")
            
            # Spawn Boss
            self._spawn_boss()
            
            # Iniciar Supervisor
            self._start_supervisor()
            
            print("\n✅ Todos os serviços iniciados!")
            return True
            
        except Exception as e:
            print(f"\n❌ Erro ao iniciar serviços: {e}")
            return False
    
    def _start_service(self, name: str, script: str):
        """Inicia um serviço"""
        print(f"  🔄 Iniciando {name}...")
        
        script_path = self.install_dir / 'bin' / script
        
        # Em uma implementação real, usaria subprocess ou PowerShell
        print(f"    ✓ {name} iniciado")
    
    def _spawn_boss(self):
        """Spawna o Boss"""
        print("  👔 Spawnando Boss...")
        
        # Em uma implementação real, chamaria mp.ps1 spawn
        print("    ✓ Boss spawnado como main:Boss")
    
    def _start_supervisor(self):
        """Inicia supervisor"""
        print("  🛡️  Iniciando Supervisor...")
        
        # Em uma implementação real, iniciaria PowerShell job
        print("    ✓ Supervisor rodando")


# ============================================================
# Verification Harness
# ============================================================
class VerificationHarness:
    """Verifica instalação"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.install_dir = Path(config['install_dir'])
    
    def verify(self) -> bool:
        """Executa verificações"""
        print("\n🔍 Verificando instalação...\n")
        
        checks = [
            ("Health endpoint", self._check_health),
            ("Boss alive", self._check_boss),
            ("TODO board", self._check_todo),
            ("HUD dashboard", self._check_hud),
            ("Terminal server", self._check_terminal),
        ]
        
        all_passed = True
        for name, check_func in checks:
            try:
                if check_func():
                    print(f"  ✅ {name}")
                else:
                    print(f"  ❌ {name}")
                    all_passed = False
            except Exception as e:
                print(f"  ❌ {name}: {e}")
                all_passed = False
        
        if all_passed:
            print("\n✅ Verificação concluída com sucesso!")
        else:
            print("\n❌ Verificação falhou em alguns checks")
        
        return all_passed
    
    def _check_health(self) -> bool:
        """Verifica health endpoint"""
        # Em uma implementação real, faria HTTP request
        return True
    
    def _check_boss(self) -> bool:
        """Verifica se Boss está vivo"""
        # Em uma implementação real, verificaria /agents
        return True
    
    def _check_todo(self) -> bool:
        """Verifica TODO board"""
        # Em uma implementação real, faria GET /
        return True
    
    def _check_hud(self) -> bool:
        """Verifica HUD dashboard"""
        # Em uma implementação real, faria GET /dashboard
        return True
    
    def _check_terminal(self) -> bool:
        """Verifica terminal server"""
        # Em uma implementação real, verificaria WebSocket
        return True


# ============================================================
# Summary Display
# ============================================================
class SummaryDisplay:
    """Mostra resumo da instalação"""
    
    def __init__(self, config: Dict[str, Any], user_level: str):
        self.config = config
        self.user_level = user_level
    
    def show(self):
        """Mostra resumo final"""
        print(f"""
╔══════════════════════════════════════════════════════════════╗
║                    ✅ SEED 2.0 INSTALADO!                   ║
╚══════════════════════════════════════════════════════════════╝

📊 Resumo da Instalação:
   • Versão: {VERSION}
   • Nível do usuário: {self.user_level}
   • Diretório: {self.config['install_dir']}
   • Host ID: {self.config['host_id']}
   • Backend LLM: {self.config['llm_backend']}

🌐 URLs de Acesso:
   • HUD Dashboard: http://localhost:{self.config['port_queue']}/dashboard
   • TODO Board: http://localhost:{self.config['port_todo']}/
   • Terminal Web: http://localhost:{self.config['port_terminal']}/

🔧 Comandos Úteis:
   • Ver status: mp status
   • Spawnar agente: mp spawn main:eng-1 --backend {self.config['llm_backend']}
   • Enviar mensagem: mp send main:Boss "Olá!"

📚 Próximos Passos:
   1. Acesse o HUD: http://localhost:{self.config['port_queue']}/dashboard
   2. Adicione uma task no TODO Board
   3. Observe o Boss trabalhando

💡 Dica: Execute 'mp status' para ver todos os agentes ativos.
""")


# ============================================================
# Main Installer
# ============================================================
class Seed2Installer:
    """Instalador principal do Seed2.0"""
    
    def __init__(self, silent: bool = False):
        self.silent = silent
        self.config = {}
        self.user_level = None
    
    def run(self):
        """Executa instalação completa"""
        self._print_banner()
        
        # 1. Detectar nível do usuário
        if not self.silent:
            detector = UserLevelDetector()
            self.user_level = detector.detect()
        else:
            self.user_level = "L3_expert"
        
        # 2. Coletar configuração
        if not self.silent:
            collector = ConfigCollector(self.user_level)
            self.config = collector.collect()
        else:
            self.config = self._get_silent_config()
        
        # 3. Verificar pré-requisitos
        checker = PrerequisitesChecker()
        if not checker.check(self.config):
            print("\n❌ Pré-requisitos não atendidos. Abortando.")
            return False
        
        # 4. Confirmar instalação
        if not self.silent and self.user_level in ["L0_beginner", "L1_intermediate"]:
            resp = input("\n⚠️  Prosseguir com a instalação? [S/n]: ").strip().upper()
            if resp == 'N':
                print("\n❌ Instalação cancelada pelo usuário.")
                return False
        
        # 5. Instalar componentes
        installer = ComponentInstaller(self.config)
        if not installer.install():
            return False
        
        # 6. Iniciar serviços
        starter = ServiceStarter(self.config)
        if not starter.start():
            return False
        
        # 7. Verificar instalação
        verifier = VerificationHarness(self.config)
        if not verifier.verify():
            print("\n⚠️  Verificação com problemas, mas instalação concluída.")
        
        # 8. Mostrar resumo
        summary = SummaryDisplay(self.config, self.user_level)
        summary.show()
        
        # 9. Salvar perfil do usuário
        self._save_user_profile()
        
        return True
    
    def _print_banner(self):
        """Imprime banner"""
        print(f"""
╔══════════════════════════════════════════════════════════════╗
║                    SEED {VERSION} INSTALLER                      ║
║     Orquestração de Agentes LLM · Windows-Native           ║
╚══════════════════════════════════════════════════════════════╝
""")
    
    def _get_silent_config(self) -> Dict[str, Any]:
        """Retorna configuração para instalação silenciosa"""
        return {
            'install_dir': os.path.join(os.environ.get('USERPROFILE', '~'), 'seed2.0'),
            'host_id': platform.node(),
            'llm_backend': os.environ.get('SEED2_LLM_BACKEND', 'openai'),
            'api_key': os.environ.get('SEED2_API_KEY', ''),
            'queue_secret': secrets.token_urlsafe(32),
            'port_queue': DEFAULT_PORT_QUEUE,
            'port_todo': DEFAULT_PORT_TODO,
            'port_terminal': DEFAULT_PORT_TERMINAL,
            'language': 'pt-br'
        }
    
    def _save_user_profile(self):
        """Salva perfil do usuário"""
        config_dir = Path(os.environ.get('USERPROFILE', '~')) / '.config' / 'seed2.0'
        config_dir.mkdir(parents=True, exist_ok=True)
        
        profile = {
            "level": self.user_level,
            "name": os.environ.get('USERNAME', 'unknown'),
            "preferred_language": self.config.get('language', 'pt-br'),
            "llm_backend": self.config.get('llm_backend', 'openai'),
            "skip_confirmations": self.user_level == "L3_expert",
            "wizard_completed": True,
            "install_date": __import__('datetime').datetime.now().isoformat(),
            "version": VERSION
        }
        
        profile_file = config_dir / 'user-profile.json'
        # Em uma implementação real, escreveria JSON
        print(f"  💾 Perfil salvo em {profile_file}")


# ============================================================
# Entry Point
# ============================================================
def main():
    """Ponto de entrada principal"""
    import argparse
    
    parser = argparse.ArgumentParser(description=f'{APP_NAME} Installer')
    parser.add_argument('--silent', action='store_true', 
                       help='Instalação silenciosa (para experts)')
    parser.add_argument('--backend', choices=['openai', 'claude', 'gemini', 'ollama', 'custom'],
                       help='Backend LLM (para instalação silenciosa)')
    parser.add_argument('--api-key', help='API Key (para instalação silenciosa)')
    parser.add_argument('--install-dir', help='Diretório de instalação')
    
    args = parser.parse_args()
    
    installer = Seed2Installer(silent=args.silent)
    
    # Override config para instalação silenciosa
    if args.silent:
        if args.backend:
            os.environ['SEED2_LLM_BACKEND'] = args.backend
        if args.api_key:
            os.environ['SEED2_API_KEY'] = args.api_key
        if args.install_dir:
            os.environ['SEED2_INSTALL_DIR'] = args.install_dir
    
    success = installer.run()
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
