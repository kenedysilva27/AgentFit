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
    docs = vector_store.similarity_search(state.nome_usuario, k=10)

    plano_encontrado = None
    dados_encontrados = None

    for doc in docs:
        content = doc.page_content
        if f"NOME_USUARIO:{state.nome_usuario}" in content:
            if "PLANO_GLOBAL:" in content and not plano_encontrado:
                plano_encontrado = content.split("PLANO_GLOBAL:", 1)[1].strip()
            if "DADOS_USUARIO:" in content and not dados_encontrados:
                try:
                    dados_str = content.split("DADOS_USUARIO:", 1)[1].strip()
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


def confirmar_ou_corrigir(pergunta, resposta, tipo="texto"):
    """Permite ao usuário confirmar ou corrigir a resposta"""
    while True:
        print(f"\nVocê respondeu: {resposta}")
        confirmacao = input("Está correto? (s/n): ").strip().lower()
        if confirmacao == 's':
            return resposta
        elif confirmacao == 'n':
            if tipo == "numero":
                resposta = extrair_numero(input(f"{pergunta}").strip())
            else:
                resposta = input(f"{pergunta}").strip()
        else:
            print("Por favor, responda 's' para sim ou 'n' para não.")


def coletar_dados_iniciais(state):
    print("="*60)
    print("CRIAÇÃO DO PLANO GLOBAL")
    print("="*60 + "\n")
    print("(Você poderá revisar e corrigir suas respostas antes de finalizar)\n")
    
    dados_temp = {}
    
    # Objetivo
    print("Qual é seu objetivo?")
    print("1. Emagrecimento")
    print("2. Ganho de massa muscular")
    print("3. Manutenção")
    print("4. Condicionamento físico")
    obj = input("Escolha (1-4): ").strip()
    objetivos = {"1": "emagrecimento", "2": "ganho de massa muscular", "3": "manutenção", "4": "condicionamento físico"}
    dados_temp['objetivo'] = objetivos.get(obj, "manutenção")
    
    # Tipo de treino
    print("\nOnde você prefere treinar?")
    print("1. Academia (com equipamentos)")
    print("2. Casa (treino com peso corporal)")
    tipo_treino = input("Escolha (1-2): ").strip()
    tipos_treino = {"1": "academia", "2": "casa"}
    dados_temp['tipo_treino'] = tipos_treino.get(tipo_treino, "casa")
    
    # Nível de atividade
    print("\nQual seu nível de atividade atual?")
    print("1. Sedentário")
    print("2. Moderado")
    print("3. Ativo")
    niv = input("Escolha (1-3): ").strip()
    niveis = {"1": "sedentário", "2": "moderado", "3": "ativo"}
    dados_temp['nivel_atividade'] = niveis.get(niv, "moderado")
    
    # Idade
    print("\nQual sua idade?")
    idade = extrair_numero(input("Idade: ").strip())
    dados_temp['idade'] = confirmar_ou_corrigir("Idade: ", idade, "numero")
    
    # Peso
    print("\nQual seu peso atual? (em kg)")
    peso = extrair_numero(input("Peso: ").strip())
    dados_temp['peso'] = confirmar_ou_corrigir("Peso (kg): ", peso, "numero")
    
    # Altura
    print("\nQual sua altura? (em cm)")
    altura = extrair_numero(input("Altura: ").strip())
    dados_temp['altura'] = confirmar_ou_corrigir("Altura (cm): ", altura, "numero")
    
    # Sexo
    print("\nQual seu sexo biológico?")
    print("1. Masculino")
    print("2. Feminino")
    sexo_input = input("Escolha (1-2): ").strip()
    sexo = {"1": "masculino", "2": "feminino"}.get(sexo_input, "não informado")
    dados_temp['sexo'] = sexo
    
    # Sono
    print("\nQuantas horas você dorme por noite normalmente?")
    sono = extrair_numero(input("Horas: ").strip())
    dados_temp['horas_sono'] = confirmar_ou_corrigir("Horas de sono: ", sono, "numero")
    
    # Restrições alimentares
    print("\nVocê tem alguma restrição alimentar?")
    restricoes = input("Restrições (ou deixe em branco): ").strip() or "nenhuma"
    dados_temp['restricoes_alimentares'] = restricoes
    
    # Limitações físicas
    print("\nVocê tem alguma lesão ou limitação física?")
    limitacoes = input("Limitações (ou deixe em branco): ").strip() or "nenhuma"
    dados_temp['limitacoes_fisicas'] = limitacoes
    
    # Email
    print("\nQual seu email para receber os planos?")
    email = input("Email: ").strip()
    dados_temp['email'] = confirmar_ou_corrigir("Email: ", email)
    
    # Calcular IMC
    imc = None
    if dados_temp['peso'] and dados_temp['altura'] and dados_temp['altura'] > 0:
        altura_m = dados_temp['altura'] / 100
        imc = round(dados_temp['peso'] / (altura_m ** 2), 1)
    
    # Revisar todos os dados
    print("\n" + "="*60)
    print("REVISÃO DOS SEUS DADOS")
    print("="*60)
    print(f"Nome: {state.nome_usuario}")
    print(f"Objetivo: {dados_temp['objetivo']}")
    print(f"Local de treino: {dados_temp['tipo_treino']}")
    print(f"Nível de atividade: {dados_temp['nivel_atividade']}")
    print(f"Idade: {dados_temp['idade']} anos")
    print(f"Peso: {dados_temp['peso']} kg")
    print(f"Altura: {dados_temp['altura']} cm")
    print(f"IMC: {imc}")
    print(f"Sexo: {dados_temp['sexo']}")
    print(f"Horas de sono: {dados_temp['horas_sono']}h")
    print(f"Restrições alimentares: {dados_temp['restricoes_alimentares']}")
    print(f"Limitações físicas: {dados_temp['limitacoes_fisicas']}")
    print(f"Email: {dados_temp['email']}")
    print("="*60)
    
    confirmacao_final = input("\nTodos os dados estão corretos? (s/n): ").strip().lower()
    if confirmacao_final != 's':
        print("\nVamos recomeçar o cadastro...")
        return coletar_dados_iniciais(state)
    
    dados_temp['nome'] = state.nome_usuario
    dados_temp['imc'] = imc
    dados_temp['data_criacao'] = datetime.now().strftime("%Y-%m-%d")
    
    state.dados_usuario = dados_temp
    
    return state


def pesquisar_evidencias_cientificas(state, tipo_plano="global"):
    """Busca evidências científicas para embasar o plano"""
    print("\nBuscando evidências científicas para seu plano...\n")
    
    objetivo = state.dados_usuario['objetivo']
    tipo_treino = state.dados_usuario['tipo_treino']
    imc = state.dados_usuario.get('imc', 'não calculado')
    
    # Queries de busca acadêmica
    queries = []
    
    if tipo_plano == "global":
        queries = [
            f"exercise training {objetivo} scientific evidence",
            f"{tipo_treino} workout {objetivo} research study",
            f"nutrition guidelines {objetivo} evidence based",
            f"sleep recovery muscle {objetivo} study"
        ]
    else:  # plano diário
        queries = [
            f"daily {tipo_treino} workout program scientific",
            f"optimal nutrition timing {objetivo} research",
            f"training recovery strategies evidence"
        ]
    
    # Usar web_search para cada query
    from langchain_community.tools import DuckDuckGoSearchRun
    search = DuckDuckGoSearchRun()
    
    resultados_pesquisa = []
    
    for query in queries:
        try:
            print(f"Pesquisando: {query}")
            resultado = search.run(query)
            resultados_pesquisa.append(f"PESQUISA: {query}\nRESULTADOS: {resultado}\n")
        except Exception as e:
            print(f"Erro na pesquisa '{query}': {e}")
            continue
    
    state.evidencias_cientificas = "\n".join(resultados_pesquisa) if resultados_pesquisa else "Nenhuma evidência adicional encontrada."
    
    print("Evidências científicas coletadas!\n")
    return state


def formatar_dados_para_email(dados):
    """Formata os dados do usuário para envio por email"""
    return f"""
SEUS DADOS CADASTRADOS:
{'='*60}

INFORMAÇÕES PESSOAIS:
- Nome: {dados.get('nome', 'N/A')}
- Idade: {dados.get('idade', 'N/A')} anos
- Peso: {dados.get('peso', 'N/A')} kg
- Altura: {dados.get('altura', 'N/A')} cm
- IMC: {dados.get('imc', 'N/A')}
- Sexo: {dados.get('sexo', 'N/A')}

OBJETIVOS E TREINO:
- Objetivo: {dados.get('objetivo', 'N/A')}
- Local de treino: {dados.get('tipo_treino', 'N/A')}
- Nível de atividade: {dados.get('nivel_atividade', 'N/A')}

SAÚDE E HÁBITOS:
- Horas de sono: {dados.get('horas_sono', 'N/A')}h por noite
- Restrições alimentares: {dados.get('restricoes_alimentares', 'N/A')}
- Limitações físicas: {dados.get('limitacoes_fisicas', 'N/A')}

Data de cadastro: {dados.get('data_criacao', 'N/A')}

{'='*60}
"""


def criar_plano_global(state):
    print("\nCriando seu plano global baseado em evidências científicas...\n")
    
    tipo_treino_desc = "academia com equipamentos" if state.dados_usuario['tipo_treino'] == "academia" else "casa com peso corporal"
    
    prompt = f"""
    Crie um PLANO GLOBAL de fitness para {state.dados_usuario['nome']} BASEADO EM EVIDÊNCIAS CIENTÍFICAS.

    DADOS DO USUÁRIO:
    {json.dumps(state.dados_usuario, indent=2, ensure_ascii=False)}

    EVIDÊNCIAS CIENTÍFICAS COLETADAS:
    {state.evidencias_cientificas}

    IMPORTANTE: 
    - O usuário treina em {tipo_treino_desc}. Todos os treinos devem ser adequados para este ambiente.
    - Use as evidências científicas acima para embasar TODAS as recomendações.
    - Cite estudos e pesquisas quando relevante.
    - Baseie-se em protocolos validados cientificamente.

    O PLANO GLOBAL deve incluir:

    1. **OBJETIVO PRINCIPAL (BASEADO EM EVIDÊNCIAS)**
    - Meta clara para os próximos 30 dias com base em estudos científicos
    - Marcos semanais de progresso realistas segundo a literatura
    - Peso alvo (se aplicável) baseado em taxas saudáveis de perda/ganho

    2. **ESTRUTURA SEMANAL DE TREINO (PROTOCOLO CIENTÍFICO)**
    - Frequência semanal ideal segundo estudos
    - Tipos de treino por dia da semana baseados em periodização científica
    - Progressão esperada conforme literatura
    - Exercícios específicos para {tipo_treino_desc} validados por pesquisas
    - Volume e intensidade baseados em evidências
    - Considerar limitações físicas: {state.dados_usuario['limitacoes_fisicas']}

    3. **DIRETRIZES ALIMENTARES (NUTRIÇÃO BASEADA EM EVIDÊNCIAS)**
    - Calorias diárias alvo calculadas (baseado em IMC {state.dados_usuario['imc']}, peso {state.dados_usuario['peso']}kg, altura {state.dados_usuario['altura']}cm)
    - Distribuição de macronutrientes segundo protocolos científicos
    - Exemplo de cardápio base com timing nutricional
    - Horários recomendados das refeições baseados em cronobiologia
    - Respeitar restrições: {state.dados_usuario['restricoes_alimentares']}

    4. **SONO E RECUPERAÇÃO (CIÊNCIA DO SONO)**
    - Meta de horas de sono baseada em estudos (atual: {state.dados_usuario['horas_sono']}h)
    - Estratégias de recuperação validadas cientificamente
    - Impacto do sono no {state.dados_usuario['objetivo']}

    5. **MÉTRICAS DE SUCESSO (MENSURAÇÃO CIENTÍFICA)**
    - Como medir o progresso de forma objetiva
    - O que observar semanalmente segundo estudos
    - Metas de peso/medidas baseadas em taxas saudáveis

    6. **REFERÊNCIAS E FUNDAMENTOS**
    - Principais conceitos científicos aplicados no plano
    - Justificativas baseadas nas evidências coletadas

    Seja específico, técnico e motivador. Este é o PLANO MESTRE adaptado para treino em {tipo_treino_desc} e FUNDAMENTADO EM CIÊNCIA.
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
            # Enviar dados cadastrados
            dados_formatados = formatar_dados_para_email(state.dados_usuario)
            enviar_plano(dados_formatados, email, state.nome_usuario, assunto="Seus Dados Cadastrados - FitAgente")
            
            # Enviar plano global
            enviar_plano(state.plano_global, email, state.nome_usuario, assunto="Seu Plano Global de Fitness - FitAgente")
            print("Emails enviados!")
        except Exception as e:
            print(f"Não foi possível enviar: {e}")
    
    print("\nPlano global criado!")
    print("="*60 + "\n")
    
    return state


def formatar_feedback_para_email(feedback):
    """Formata o feedback diário para envio por email"""
    return f"""
    SEU FEEDBACK DIÁRIO:
    {'='*60}

    Data: {feedback.get('data', 'N/A')}

    TREINO EXECUTADO:
    {feedback.get('treino_executado', 'N/A')}

    ALIMENTAÇÃO:
    {feedback.get('alimentacao', 'N/A')}

    SONO:
    {feedback.get('horas_sono', 'N/A')} horas

    COMO ESTÁ SE SENTINDO:
    {feedback.get('sentimento', 'N/A')}

    OBSERVAÇÕES ADICIONAIS:
    {feedback.get('observacoes', 'N/A')}

    {'='*60}
    """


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
    print("\nCriando seu plano diário personalizado baseado em evidências...\n")
    
    docs_historico = vector_store.similarity_search(f"FEEDBACK_DIARIO:{state.nome_usuario}", k=10)
    historico = "\n".join([d.page_content for d in docs_historico]) if docs_historico else "Sem histórico anterior."
    
    tipo_treino_desc = "academia com equipamentos" if state.dados_usuario['tipo_treino'] == "academia" else "casa com peso corporal"
    
    prompt = f"""
    Você é o personal trainer de {state.nome_usuario} e trabalha BASEADO EM EVIDÊNCIAS CIENTÍFICAS.

    PLANO GLOBAL (OBJETIVO PRINCIPAL):
    {state.plano_global}

    DADOS DO USUÁRIO:
    - Tipo de treino: {tipo_treino_desc}
    - Peso: {state.dados_usuario['peso']}kg
    - Altura: {state.dados_usuario['altura']}cm
    - IMC: {state.dados_usuario['imc']}
    - Limitações: {state.dados_usuario['limitacoes_fisicas']}

    EVIDÊNCIAS CIENTÍFICAS RELEVANTES:
    {state.evidencias_cientificas}

    HISTÓRICO DOS ÚLTIMOS DIAS:
    {historico}

    FEEDBACK DO DIA ANTERIOR:
    {json.dumps(state.feedback_diario, indent=2, ensure_ascii=False)}

    Crie o PLANO DIÁRIO para HOJE BASEADO EM EVIDÊNCIAS:

    1. **ANÁLISE DO DIA ANTERIOR (CIENTÍFICA)**
    - O que funcionou bem segundo princípios de treinamento
    - O que precisa melhorar baseado em evidências
    - Impacto no objetivo global

    2. **TREINO DE HOJE (PROTOCOLO CIENTÍFICO)**
    - Treino específico e detalhado para hoje em {tipo_treino_desc}
    - Se não treinou ontem: ajuste baseado em princípios de recuperação
    - Se treinou: progressão adequada segundo periodização
    - Exercícios, séries, repetições com fundamento científico
    - Considerar limitações físicas
    - Intensidade e volume apropriados

    3. **ALIMENTAÇÃO DE HOJE (NUTRIÇÃO BASEADA EM EVIDÊNCIAS)**
    - Cardápio completo (café, almoço, jantar, lanches)
    - Ajustes baseados no feedback e em timing nutricional
    - Horários sugeridos segundo cronobiologia
    - Respeitar restrições alimentares
    - Macros e calorias apropriadas

    4. **RECUPERAÇÃO E SONO**
    - Estratégias de recuperação para hoje
    - Recomendações para melhorar o sono

    5. **META DO DIA**
    - O que alcançar hoje de forma mensurável
    - Como medir o sucesso

    6. **MOTIVAÇÃO BASEADA EM CIÊNCIA**
    - Mensagem motivacional com fatos científicos
    - Lembrete do objetivo global

    Seja específico sobre HOJE. Use evidências científicas para justificar as escolhas. Crie um plano adaptado para {tipo_treino_desc}.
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
            # Enviar feedback diário
            feedback_formatado = formatar_feedback_para_email(state.feedback_diario)
            enviar_plano(feedback_formatado, email, state.nome_usuario, assunto="Seu Feedback Diário - FitAgente")
            
            # Enviar plano diário
            enviar_plano(state.plano_diario, email, state.nome_usuario, assunto="Seu Plano Diário de Fitness - FitAgente")
            print("Emails enviados!")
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
workflow.add_node("pesquisar_evidencias_global", lambda state: pesquisar_evidencias_cientificas(state, "global"))
workflow.add_node("criar_plano_global", criar_plano_global)
workflow.add_node("salvar_plano_global", salvar_plano_global)
workflow.add_node("coletar_feedback_diario", coletar_feedback_diario)
workflow.add_node("pesquisar_evidencias_diario", lambda state: pesquisar_evidencias_cientificas(state, "diario"))
workflow.add_node("criar_plano_diario", criar_plano_diario)
workflow.add_node("salvar_plano_diario", salvar_plano_diario)

workflow.set_entry_point("coletar_nome")
workflow.add_edge("coletar_nome", "verificar_usuario_no_faiss")
workflow.add_conditional_edges("verificar_usuario_no_faiss", decidir_fluxo)

# Fluxo novo usuário
workflow.add_edge("coletar_dados_iniciais", "pesquisar_evidencias_global")
workflow.add_edge("pesquisar_evidencias_global", "criar_plano_global")
workflow.add_edge("criar_plano_global", "salvar_plano_global")
workflow.add_edge("salvar_plano_global", END)

# Fluxo usuário existente
workflow.add_edge("coletar_feedback_diario", "pesquisar_evidencias_diario")
workflow.add_edge("pesquisar_evidencias_diario", "criar_plano_diario")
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