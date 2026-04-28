# FitAgente — Agente de Fitness com IA

Assistente de fitness pessoal baseado em inteligência artificial. Gera planos de treino globais e diários personalizados, utiliza busca de evidências científicas via web e envia os planos por e-mail.

## Funcionalidades

- Reconhece usuários recorrentes via banco de dados vetorial (FAISS)
- Coleta dados do usuário: objetivo, nível de atividade, disponibilidade, restrições
- Pesquisa evidências científicas atualizadas com DuckDuckGo
- Gera plano de fitness global (estrutura de longo prazo)
- Gera plano diário personalizado com base no feedback do dia
- Envia os planos por e-mail via Gmail SMTP

## Estrutura do Projeto

```
fitness_agent_project/
├── config/
│   └── settings.py          # Inicialização do LLM (GPT-4o) e embeddings
├── memory/
│   └── index.faiss          # Banco vetorial local (criado automaticamente)
├── models/
│   └── estado.py            # Modelo de estado do agente (Pydantic)
├── services/
│   ├── email_sender.py      # Envio de e-mail via Gmail SMTP
│   └── vector_store_service.py  # Inicialização do FAISS
├── utils/
│   └── helpers.py           # Funções auxiliares
├── streamlit_app.py         # Interface web (principal)
├── fit_agent.py             # Interface via terminal (alternativa)
├── .env                     # Variáveis de ambiente (não versionado)
└── requirements.txt
```

## Pré-requisitos

- Python 3.10+
- Conta OpenAI com acesso à API
- Conta Gmail com [App Password](https://myaccount.google.com/apppasswords) habilitada

## Instalação

```bash
# Clone ou baixe o projeto
cd fitness_agent_project

# Crie e ative um ambiente virtual
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Linux/macOS

# Instale as dependências
pip install -r requirements.txt
```

## Configuração

Crie um arquivo `.env` na raiz do projeto:

```env
API_KEY=sua_chave_openai
REMETENTE_EMAIL=seu_email@gmail.com
REMETENTE_SENHA=sua_app_password_gmail
```

> A senha do Gmail deve ser uma **App Password** de 16 caracteres, não a senha da conta.  
> Gere em: https://myaccount.google.com/apppasswords

## Como Executar

### Interface Web (Streamlit)

```bash
python -m streamlit run streamlit_app.py
```

Acesse no navegador: `http://localhost:8501`

### Interface Terminal

```bash
python fit_agent.py
```

## Fluxo do Agente

1. Usuário informa o nome
2. Sistema verifica se há histórico no FAISS
3. **Novo usuário**: coleta dados (objetivo, treino, peso, altura, idade, disponibilidade, restrições)
4. Pesquisa evidências científicas para o perfil
5. Gera o plano de fitness global
6. Coleta feedback do dia (sono, energia, dores, refeições)
7. Gera o plano diário com base no feedback
8. Envia plano global e diário por e-mail

## Arquitetura

| Componente | Tecnologia |
|---|---|
| LLM | GPT-4o via LangChain |
| Orquestração | LangGraph (StateGraph) |
| Memória | FAISS (vetorial local) |
| Busca web | DuckDuckGo Search |
| Interface web | Streamlit |
| E-mail | Gmail SMTP (smtplib + TLS) |

https://github.com/user-attachments/assets/3b78331c-72f7-4599-9ab7-6fe9e94a3f70
