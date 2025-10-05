import json
from datetime import datetime
from langchain_core.messages import SystemMessage
from langgraph.graph import StateGraph, END

from models import Estado
from config import llm
from services import enviar_plano, init_vector_store
from utils import extrair_numero


vector_store = init_vector_store()


def coletar_nome(state):
    print("\n" + "="*60)
    print("FIT AGENTE")
    print("="*60 + "\n")
    state.nome_usuario = input("Qual é o seu nome? ").strip()
    return state


def verificar_usuario_no_faiss(state):
    docs = vector_store.similarity_search(f"NOME_USUARIO:{state.nome_usuario}", k=5)
    
    plano_encontrado = None
    dados_encontrados = None
    
    for doc in docs:
        if f"NOME_USUARIO:{state.nome_usuario}" in doc.page_content:
            if "PLANO_GLOBAL:" in doc.page_content:
                plano_encontrado = doc.page_content.split("PLANO_GLOBAL:", 1)[1].strip()
            if "DADOS_USUARIO:" in doc.page_content:
                try:
                    dados_str = doc.page_content.split("DADOS_USUARIO:", 1)[1].strip()
                    dados_encontrados = json.loads(dados_str)
                except:
                    pass
    
    if plano_encontrado and dados_encontrados:
        state.tem_plano_global = True
        state.plano_global = plano_encontrado
        state.dados_usuario = dados_encontrados
        print(f"\nBem-vindo de volta, {state.nome_usuario}!")
        print("Plano global encontrado! Vamos ao acompanhamento diário.\n")
    else:
        state.tem_plano_global = False
        print(f"\nOlá, {state.nome_usuario}! É a primeira vez aqui.")
        print("Vamos criar seu plano global primeiro.\n")
    
    return state


def decidir_fluxo(state):
    return "coletar_feedback_diario" if state.tem_plano_global else "coletar_dados_iniciais"


def coletar_dados_iniciais(state):
    print("="*60)
    print("CRIAÇÃO DO PLANO GLOBAL")
    print("="*60 + "\n")
    
    print("Qual é seu objetivo?")
    print("1. Emagrecimento")
    print("2. Ganho de massa muscular")
    print("3. Manutenção")
    print("4. Condicionamento físico")
    obj = input("Escolha (1-4): ").strip()
    objetivos = {"1": "emagrecimento", "2": "ganho de massa muscular", "3": "manutenção", "4": "condicionamento físico"}
    
    print("\nQual seu nível de atividade atual?")
    print("1. Sedentário")
    print("2. Moderado")
    print("3. Ativo")
    niv = input("Escolha (1-3): ").strip()
    niveis = {"1": "sedentário", "2": "moderado", "3": "ativo"}
    
    print("\nQuantas horas você dorme por noite normalmente?")
    sono = extrair_numero(input("Horas: ").strip())
    
    print("\nVocê tem alguma restrição alimentar?")
    restricoes = input("Restrições (ou deixe em branco): ").strip() or "nenhuma"
    
    print("\nQual seu email para receber os planos?")
    email = input("Email: ").strip()
    
    state.dados_usuario = {
        "nome": state.nome_usuario,
        "objetivo": objetivos.get(obj, "manutenção"),
        "nivel_atividade": niveis.get(niv, "moderado"),
        "horas_sono": sono,
        "restricoes_alimentares": restricoes,
        "email": email,
        "data_criacao": datetime.now().strftime("%Y-%m-%d")
    }
    
    return state


def criar_plano_global(state):
    print("\nCriando seu plano global...\n")
    
    prompt = f"""
    Crie um PLANO GLOBAL de fitness para {state.dados_usuario['nome']}.

    DADOS DO USUÁRIO:
    {json.dumps(state.dados_usuario, indent=2, ensure_ascii=False)}

    O PLANO GLOBAL deve incluir:

    1. **OBJETIVO PRINCIPAL**
    - Meta clara para os próximos 30 dias
    - Marcos semanais de progresso

    2. **ESTRUTURA SEMANAL DE TREINO**
    - Frequência semanal ideal
    - Tipos de treino por dia da semana
    - Progressão esperada

    3. **DIRETRIZES ALIMENTARES**
    - Calorias diárias alvo
    - Distribuição de macronutrientes
    - Exemplo de cardápio base
    - Horários recomendados das refeições

    4. **SONO E RECUPERAÇÃO**
    - Meta de horas de sono
    - Estratégias de recuperação

    5. **MÉTRICAS DE SUCESSO**
    - Como medir o progresso
    - O que observar semanalmente

    Seja específico e motivador. Este é o PLANO MESTRE.
    """
    
    resposta = llm.invoke([SystemMessage(content=prompt)])
    state.plano_global = resposta.content
    return state


def salvar_plano_global(state):
    """Salvar nome do usuário, dados e plano global no FAISS"""
    vector_store.add_texts([
        f"NOME_USUARIO:{state.nome_usuario} PLANO_GLOBAL:{state.plano_global}",
        f"NOME_USUARIO:{state.nome_usuario} DADOS_USUARIO:{json.dumps(state.dados_usuario, ensure_ascii=False)}"
    ])
    vector_store.save_local("memory")
    
    print("="*60)
    print("PLANO GLOBAL CRIADO E SALVO!")
    print("="*60 + "\n")
    print(state.plano_global)
    print("\n" + "="*60)
    
    email = state.dados_usuario.get("email")
    if email and "@" in email:
        print(f"\nEnviando para {email}...")
        try:
            enviar_plano(state.plano_global, email, state.nome_usuario)
            print("Email enviado!")
        except Exception as e:
            print(f"Não foi possível enviar: {e}")
    
    print("\nPlano global criado!")
    print("="*60 + "\n")
    
    return state


def coletar_feedback_diario(state):
    print("="*60)
    print("ACOMPANHAMENTO DIÁRIO")
    print("="*60 + "\n")
    
    print("Vamos revisar seu dia anterior:\n")
    
    print("1. Você executou o treino previsto? O que fez?")
    treino = input("Resposta: ").strip()
    
    print("\n2. Você seguiu o plano alimentar? Como foi?")
    alimentacao = input("Resposta: ").strip()
    
    print("\n3. Quantas horas você dormiu?")
    sono = extrair_numero(input("Horas: ").strip())
    
    print("\n4. Como está se sentindo? (energia, disposição, dores)")
    sentimento = input("Resposta: ").strip()
    
    print("\n5. Alguma observação adicional?")
    obs = input("Observações: ").strip() or "nenhuma"
    
    state.feedback_diario = {
        "data": datetime.now().strftime("%Y-%m-%d"),
        "treino_executado": treino,
        "alimentacao": alimentacao,
        "horas_sono": sono,
        "sentimento": sentimento,
        "observacoes": obs
    }
    
    return state

def criar_plano_diario(state):
    print("\nCriando seu plano diário personalizado...\n")
    
    docs_historico = vector_store.similarity_search(f"FEEDBACK_DIARIO:{state.nome_usuario}", k=5)
    historico = "\n".join([d.page_content for d in docs_historico]) if docs_historico else "Sem histórico anterior."
    
    prompt = f"""
    Você é o personal trainer de {state.nome_usuario}.

    PLANO GLOBAL (OBJETIVO PRINCIPAL):
    {state.plano_global}

    HISTÓRICO DOS ÚLTIMOS DIAS:
    {historico}

    FEEDBACK DO DIA ANTERIOR:
    {json.dumps(state.feedback_diario, indent=2, ensure_ascii=False)}

    Crie o PLANO DIÁRIO para HOJE com base no feedback:

    1. **ANÁLISE DO DIA ANTERIOR**
    - O que funcionou bem
    - O que precisa melhorar
    - Impacto no objetivo global

    2. **TREINO DE HOJE**
    - Treino específico e detalhado para hoje
    - Se não treinou ontem: ajuste para compensar
    - Se treinou: progressão adequada
    - Exercícios, séries, repetições

    3. **ALIMENTAÇÃO DE HOJE**
    - Cardápio completo (café, almoço, jantar, lanches)
    - Ajustes baseados no feedback
    - Horários sugeridos

    4. **META DO DIA**
    - O que alcançar hoje
    - Como medir o sucesso

    5. **MOTIVAÇÃO**
    - Mensagem motivacional
    - Lembrete do objetivo global

    Seja específico sobre HOJE. Não repita o plano global, crie algo novo para hoje.
    """
    
    resposta = llm.invoke([SystemMessage(content=prompt)])
    state.plano_diario = resposta.content
    return state


def salvar_plano_diario(state):
    data = state.feedback_diario['data']
    
    vector_store.add_texts([
        f"NOME_USUARIO:{state.nome_usuario} FEEDBACK_DIARIO:{data} {json.dumps(state.feedback_diario, ensure_ascii=False)}",
        f"NOME_USUARIO:{state.nome_usuario} PLANO_DIARIO:{data} {state.plano_diario}"
    ])
    vector_store.save_local("memory")
    
    print("="*60)
    print("PLANO DIÁRIO CRIADO!")
    print("="*60 + "\n")
    print(state.plano_diario)
    print("\n" + "="*60)
    
    email = state.dados_usuario.get("email")
    if email and "@" in email:
        print(f"\nEnviando para {email}...")
        try:
            enviar_plano(state.plano_diario, email, state.nome_usuario)
            print("Email enviado!")
        except Exception as e:
            print(f"Não foi possível enviar: {e}")
    
    print("\nPlano do dia pronto! Volte amanhã para continuar.")
    print("="*60 + "\n")
    
    return state


# Workflow
workflow = StateGraph(Estado)

workflow.add_node("coletar_nome", coletar_nome)
workflow.add_node("verificar_usuario_no_faiss", verificar_usuario_no_faiss)
workflow.add_node("coletar_dados_iniciais", coletar_dados_iniciais)
workflow.add_node("criar_plano_global", criar_plano_global)
workflow.add_node("salvar_plano_global", salvar_plano_global)
workflow.add_node("coletar_feedback_diario", coletar_feedback_diario)
workflow.add_node("criar_plano_diario", criar_plano_diario)
workflow.add_node("salvar_plano_diario", salvar_plano_diario)

workflow.set_entry_point("coletar_nome")
workflow.add_edge("coletar_nome", "verificar_usuario_no_faiss")
workflow.add_conditional_edges("verificar_usuario_no_faiss", decidir_fluxo)

# Fluxo novo usuário
workflow.add_edge("coletar_dados_iniciais", "criar_plano_global")
workflow.add_edge("criar_plano_global", "salvar_plano_global")
workflow.add_edge("salvar_plano_global", END)

# Fluxo usuário existente
workflow.add_edge("coletar_feedback_diario", "criar_plano_diario")
workflow.add_edge("criar_plano_diario", "salvar_plano_diario")
workflow.add_edge("salvar_plano_diario", END)

app = workflow.compile()


def executar_agente():
    try:
        estado = Estado()
        app.invoke(estado)
    except KeyboardInterrupt:
        print("\n\nAté logo!")
    except Exception as e:
        print(f"\nErro: {e}")

if __name__ == "__main__":
    executar_agente()