# Projeto Agente de Fitness Inteligente

Este projeto apresenta um agente de fitness inteligente desenvolvido em Python. A estrutura do projeto segue as melhores práticas de desenvolvimento de software, utilizando um design modular e de fácil manutenção, com a separação de responsabilidades em diferentes módulos.

## Estrutura do Projeto

O projeto está organizado da seguinte forma:

```
fitness_agent_project/
├── config/
│   ├── __init__.py
│   └── settings.py
├── models/
│   ├── __init__.py
│   └── estado.py
├── services/
│   ├── __init__.py
│   ├── email_sender.py
│   └── vector_store_service.py
├── utils/
│   ├── __init__.py
│   └── helpers.py
├── fit_agent.py
├── requirements.txt
└── README.md
```

- **`config/`**: Módulo de configuração, onde são inicializados o modelo de linguagem e os embeddings.
- **`models/`**: Contém os modelos de dados da aplicação, como a classe `Estado`.
- **`services/`**: Módulos de serviços, como o `email_sender` para envio de e-mails e o `vector_store_service` para interagir com o FAISS.
- **`utils/`**: Funções utilitárias que podem ser usadas em várias partes do projeto.
- **`fit_agent.py`**: O arquivo principal que contém a lógica do agente e o fluxo de execução.
- **`requirements.txt`**: Lista de dependências do projeto.
- **`README.md`**: Documentação do projeto.

## Agente de Fitness

O agente de fitness é um assistente pessoal que cria planos de treino e acompanhamento diário para os usuários. Ele armazena o histórico do usuário e utiliza essas informações para gerar planos personalizados.

**Funcionalidades:**

- Coleta de dados do usuário (objetivos, nível de atividade, etc.).
- Criação de planos de fitness globais e diários.
- Armazenamento de histórico do usuário em um banco de dados vetorial (FAISS).
- Envio de planos por e-mail.

## Como Executar

1. **Instale as dependências:**

   ```bash
   pip install -r requirements.txt
   ```

2. **Configure as variáveis de ambiente:**

   Crie um arquivo `.env` na raiz do projeto com a sua chave de API da OpenAI:

   ```
   API_KEY="sua_chave_de_api"
   ```

3. **Execute o agente:**

   ```bash
   python fit_agent.py
   ```

   
https://github.com/user-attachments/assets/3b78331c-72f7-4599-9ab7-6fe9e94a3f70
