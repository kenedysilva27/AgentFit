import streamlit as st
import json
from datetime import datetime
from langchain_core.messages import SystemMessage

from config.settings import llm
from services.email_sender import enviar_plano
from services.vector_store_service import init_vector_store


@st.cache_resource
def get_vector_store():
    return init_vector_store()


def verificar_usuario(nome: str, vs):
    docs = vs.similarity_search(nome, k=10)
    plano_encontrado = None
    dados_encontrados = None
    for doc in docs:
        content = doc.page_content
        if f"NOME_USUARIO:{nome}" in content:
            if "PLANO_GLOBAL:" in content and not plano_encontrado:
                plano_encontrado = content.split("PLANO_GLOBAL:", 1)[1].strip()
            if "DADOS_USUARIO:" in content and not dados_encontrados:
                try:
                    dados_str = content.split("DADOS_USUARIO:", 1)[1].strip()
                    dados_encontrados = json.loads(dados_str)
                except Exception:
                    pass
    return plano_encontrado, dados_encontrados


def pesquisar_evidencias(objetivo: str, tipo_treino: str, tipo_plano: str = "global") -> str:
    try:
        from langchain_community.tools import DuckDuckGoSearchRun
        search = DuckDuckGoSearchRun()
        if tipo_plano == "global":
            queries = [
                f"exercise training {objetivo} scientific evidence",
                f"{tipo_treino} workout {objetivo} research study",
                f"nutrition guidelines {objetivo} evidence based",
                f"sleep recovery {objetivo} study",
            ]
        else:
            queries = [
                f"daily {tipo_treino} workout program scientific",
                f"optimal nutrition timing {objetivo} research",
                f"training recovery strategies evidence",
            ]
        resultados = []
        for query in queries:
            try:
                resultado = search.run(query)
                resultados.append(f"PESQUISA: {query}\nRESULTADOS: {resultado}\n")
            except Exception:
                continue
        return "\n".join(resultados) if resultados else "Nenhuma evidência adicional encontrada."
    except Exception:
        return "Pesquisa de evidências indisponível no momento."


def gerar_plano_global(dados: dict, evidencias: str) -> str:
    tipo_treino_desc = (
        "academia com equipamentos" if dados["tipo_treino"] == "academia"
        else "casa com peso corporal"
    )
    prompt = f"""
Crie um PLANO GLOBAL de fitness para {dados['nome']} BASEADO EM EVIDÊNCIAS CIENTÍFICAS.

DADOS DO USUÁRIO:
{json.dumps(dados, indent=2, ensure_ascii=False)}

EVIDÊNCIAS CIENTÍFICAS COLETADAS:
{evidencias}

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
   - Exercícios específicos para {tipo_treino_desc} validados por pesquisas
   - Volume e intensidade baseados em evidências
   - Considerar limitações físicas: {dados['limitacoes_fisicas']}

3. **DIRETRIZES ALIMENTARES (NUTRIÇÃO BASEADA EM EVIDÊNCIAS)**
   - Calorias diárias alvo calculadas (IMC {dados['imc']}, peso {dados['peso']}kg, altura {dados['altura']}cm)
   - Distribuição de macronutrientes segundo protocolos científicos
   - Exemplo de cardápio base com timing nutricional
   - Respeitar restrições: {dados['restricoes_alimentares']}

4. **SONO E RECUPERAÇÃO (CIÊNCIA DO SONO)**
   - Meta de horas de sono baseada em estudos (atual: {dados['horas_sono']}h)
   - Estratégias de recuperação validadas cientificamente

5. **MÉTRICAS DE SUCESSO**
   - Como medir o progresso de forma objetiva
   - Metas de peso/medidas baseadas em taxas saudáveis

6. **REFERÊNCIAS E FUNDAMENTOS**
   - Principais conceitos científicos aplicados no plano

Seja específico, técnico e motivador. Este é o PLANO MESTRE adaptado para treino em {tipo_treino_desc}.
    """
    resposta = llm.invoke([SystemMessage(content=prompt)])
    return resposta.content


def gerar_plano_diario(nome: str, dados: dict, plano_global: str, evidencias: str,
                       feedback: dict, historico: str) -> str:
    tipo_treino_desc = (
        "academia com equipamentos" if dados["tipo_treino"] == "academia"
        else "casa com peso corporal"
    )
    prompt = f"""
Você é o personal trainer de {nome} e trabalha BASEADO EM EVIDÊNCIAS CIENTÍFICAS.

PLANO GLOBAL (OBJETIVO PRINCIPAL):
{plano_global}

DADOS DO USUÁRIO:
- Tipo de treino: {tipo_treino_desc}
- Peso: {dados['peso']}kg | Altura: {dados['altura']}cm | IMC: {dados['imc']}
- Limitações: {dados['limitacoes_fisicas']}

EVIDÊNCIAS CIENTÍFICAS RELEVANTES:
{evidencias}

HISTÓRICO DOS ÚLTIMOS DIAS:
{historico}

FEEDBACK DO DIA ANTERIOR:
{json.dumps(feedback, indent=2, ensure_ascii=False)}

Crie o PLANO DIÁRIO para HOJE BASEADO EM EVIDÊNCIAS:

1. **ANÁLISE DO DIA ANTERIOR (CIENTÍFICA)**
2. **TREINO DE HOJE (PROTOCOLO CIENTÍFICO)** — específico para {tipo_treino_desc}
3. **ALIMENTAÇÃO DE HOJE (NUTRIÇÃO BASEADA EM EVIDÊNCIAS)**
4. **RECUPERAÇÃO E SONO**
5. **META DO DIA**
6. **MOTIVAÇÃO BASEADA EM CIÊNCIA**

Seja específico sobre HOJE.
    """
    resposta = llm.invoke([SystemMessage(content=prompt)])
    return resposta.content


def formatar_dados_email(dados: dict) -> str:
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
    """.strip()


def formatar_feedback_email(feedback: dict) -> str:
    return f"""
SEU FEEDBACK DIÁRIO:
{'='*60}

Data: {feedback.get('data', 'N/A')}
Treino executado: {feedback.get('treino_executado', 'N/A')}
Alimentação: {feedback.get('alimentacao', 'N/A')}
Sono: {feedback.get('horas_sono', 'N/A')} horas
Como está se sentindo: {feedback.get('sentimento', 'N/A')}
Observações: {feedback.get('observacoes', 'N/A')}

{'='*60}
    """.strip()


def enviar_emails(conteudo_list: list, email: str, nome: str, assuntos: list) -> list[bool]:
    resultados = []
    for conteudo, assunto in zip(conteudo_list, assuntos):
        r = enviar_plano(conteudo, email, nome, assunto=assunto)
        resultados.append(r)
    return resultados



def init_session():
    defaults = {
        "step": "nome",
        "nome": "",
        "tem_plano_global": False,
        "dados_usuario": {},
        "plano_global": "",
        "plano_diario": "",
        "feedback_diario": {},
        "evidencias": "",
        "email_status": [],
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def reset_session():
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()



st.set_page_config(page_title="FitAgente", layout="centered")
init_session()
vs = get_vector_store()

st.title("FitAgente")
st.caption("Personal trainer inteligente baseado em evidências científicas")
st.divider()

step = st.session_state.step


# STEP: NOME
if step == "nome":
    st.subheader("Bem-vindo ao FitAgente")
    with st.form("form_nome"):
        nome = st.text_input("Qual é o seu nome?", placeholder="Digite seu nome...")
        submitted = st.form_submit_button("Continuar", use_container_width=True)
    if submitted:
        if nome.strip():
            st.session_state.nome = nome.strip()
            st.session_state.step = "verificando"
            st.rerun()
        else:
            st.error("Por favor, insira seu nome.")


# STEP: VERIFICANDO
elif step == "verificando":
    with st.spinner(f"Verificando cadastro de {st.session_state.nome}..."):
        plano, dados = verificar_usuario(st.session_state.nome, vs)
    if plano and dados:
        st.session_state.tem_plano_global = True
        st.session_state.plano_global = plano
        st.session_state.dados_usuario = dados
        st.session_state.step = "feedback"
    else:
        st.session_state.tem_plano_global = False
        st.session_state.step = "dados_iniciais"
    st.rerun()


# STEP: DADOS INICIAIS (novo usuário)
elif step == "dados_iniciais":
    st.subheader(f"Olá, {st.session_state.nome}. Vamos criar seu plano.")
    st.info("Preencha seus dados para criarmos um plano personalizado baseado em evidências científicas.")

    with st.form("form_dados"):
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**Objetivos e Perfil**")
            objetivo = st.selectbox(
                "Objetivo",
                ["emagrecimento", "ganho de massa muscular", "manutenção", "condicionamento físico"],
            )
            tipo_treino = st.radio("Local de treino", ["academia", "casa"])
            nivel_atividade = st.selectbox(
                "Nível de atividade atual", ["sedentário", "moderado", "ativo"]
            )
            sexo = st.radio("Sexo biológico", ["masculino", "feminino"])

        with col2:
            st.markdown("**Medidas e Saúde**")
            idade = st.number_input("Idade (anos)", min_value=14, max_value=100, value=25)
            peso = st.number_input("Peso (kg)", min_value=30.0, max_value=300.0, value=70.0, step=0.5)
            altura = st.number_input("Altura (cm)", min_value=100, max_value=250, value=170)
            horas_sono = st.number_input("Horas de sono por noite", min_value=3, max_value=14, value=7)

        st.markdown("**Informações adicionais**")
        restricoes = st.text_input(
            "Restrições alimentares",
            placeholder="Ex: lactose, glúten… ou deixe em branco",
        )
        limitacoes = st.text_input(
            "Lesões ou limitações físicas",
            placeholder="Ex: joelho, coluna… ou deixe em branco",
        )
        email = st.text_input("Email para receber o plano", placeholder="seu@email.com")

        submitted = st.form_submit_button("Criar Plano Global", use_container_width=True)

    if submitted:
        if not email or "@" not in email:
            st.error("Por favor, insira um email válido.")
        else:
            imc = None
            if peso and altura and altura > 0:
                imc = round(peso / (altura / 100) ** 2, 1)

            st.session_state.dados_usuario = {
                "nome": st.session_state.nome,
                "objetivo": objetivo,
                "tipo_treino": tipo_treino,
                "nivel_atividade": nivel_atividade,
                "idade": int(idade),
                "peso": float(peso),
                "altura": int(altura),
                "imc": imc,
                "sexo": sexo,
                "horas_sono": int(horas_sono),
                "restricoes_alimentares": restricoes.strip() or "nenhuma",
                "limitacoes_fisicas": limitacoes.strip() or "nenhuma",
                "email": email.strip(),
                "data_criacao": datetime.now().strftime("%Y-%m-%d"),
            }
            st.session_state.step = "gerando_global"
            st.rerun()


# STEP: GERANDO PLANO GLOBAL
elif step == "gerando_global":
    dados = st.session_state.dados_usuario
    st.subheader("Criando seu plano global…")
    progress = st.progress(0, text="Buscando evidências científicas…")

    with st.spinner("Pesquisando evidências científicas (pode levar alguns instantes)…"):
        evidencias = pesquisar_evidencias(dados["objetivo"], dados["tipo_treino"], "global")
        st.session_state.evidencias = evidencias
    progress.progress(45, text="Gerando plano personalizado com IA…")

    with st.spinner("Gerando plano com GPT-4o…"):
        plano = gerar_plano_global(dados, evidencias)
        st.session_state.plano_global = plano
    progress.progress(80, text="Salvando e enviando por email…")

    vs.add_texts([
        f"NOME_USUARIO:{st.session_state.nome} PLANO_GLOBAL:{plano}",
        f"NOME_USUARIO:{st.session_state.nome} DADOS_USUARIO:{json.dumps(dados, ensure_ascii=False)}",
    ])
    vs.save_local("memory")

    email = dados.get("email", "")
    if email and "@" in email:
        resultados = enviar_emails(
            [formatar_dados_email(dados), plano],
            email,
            st.session_state.nome,
            ["Seus Dados Cadastrados - FitAgente", "Seu Plano Global de Fitness - FitAgente"],
        )
        st.session_state.email_status = resultados

    progress.progress(100, text="Concluído!")
    st.session_state.step = "plano_global"
    st.rerun()


# STEP: PLANO GLOBAL
elif step == "plano_global":
    st.subheader(f"Plano Global — {st.session_state.nome}")
    st.success("Plano global criado e salvo com sucesso.")

    email_status = st.session_state.get("email_status", [])
    if email_status:
        if all(email_status):
            st.success("Emails enviados com sucesso para " + st.session_state.dados_usuario.get("email", ""))
        else:
            st.warning("Houve um problema ao enviar os emails. Verifique as variáveis REMETENTE_EMAIL e REMETENTE_SENHA no arquivo .env")

    with st.expander("Ver plano completo", expanded=True):
        st.markdown(st.session_state.plano_global)

    st.divider()
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Check-in Diário", use_container_width=True):
            st.session_state.step = "feedback"
            st.rerun()
    with col2:
        if st.button("Nova Sessão", use_container_width=True):
            reset_session()


# STEP: FEEDBACK DIÁRIO (usuário existente)
elif step == "feedback":
    st.subheader(f"Check-in Diário — {st.session_state.nome}")
    st.success(f"Bem-vindo de volta, {st.session_state.nome}.")

    with st.expander("Ver Plano Global", expanded=False):
        st.markdown(st.session_state.plano_global)

    st.markdown("**Vamos revisar seu dia anterior:**")
    with st.form("form_feedback"):
        treino = st.text_area(
            "1. Você executou o treino previsto? O que fez?",
            placeholder="Descreva seu treino de ontem…",
        )
        alimentacao = st.text_area(
            "2. Você seguiu o plano alimentar? Como foi?",
            placeholder="Como foi sua alimentação…",
        )
        sono = st.number_input("3. Quantas horas você dormiu?", min_value=1, max_value=14, value=7)
        sentimento = st.text_area(
            "4. Como está se sentindo? (energia, disposição, dores)",
            placeholder="Descreva como se sente…",
        )
        obs = st.text_area("5. Alguma observação adicional?", placeholder="Opcional…")

        submitted = st.form_submit_button("Gerar Plano do Dia", use_container_width=True)

    if submitted:
        st.session_state.feedback_diario = {
            "data": datetime.now().strftime("%Y-%m-%d"),
            "treino_executado": treino or "não informado",
            "alimentacao": alimentacao or "não informado",
            "horas_sono": int(sono),
            "sentimento": sentimento or "não informado",
            "observacoes": obs or "nenhuma",
        }
        st.session_state.step = "gerando_diario"
        st.rerun()

    if st.button("Nova Sessão", use_container_width=False):
        reset_session()


# STEP: GERANDO PLANO DIÁRIO
elif step == "gerando_diario":
    nome = st.session_state.nome
    dados = st.session_state.dados_usuario
    feedback = st.session_state.feedback_diario

    st.subheader("Criando seu plano diário…")
    progress = st.progress(0, text="Buscando evidências científicas…")

    with st.spinner("Pesquisando evidências…"):
        evidencias = pesquisar_evidencias(dados["objetivo"], dados["tipo_treino"], "diario")
        st.session_state.evidencias = evidencias
    progress.progress(30, text="Buscando histórico de treinos…")

    docs_historico = vs.similarity_search(f"FEEDBACK_DIARIO:{nome}", k=10)
    historico = "\n".join([d.page_content for d in docs_historico]) if docs_historico else "Sem histórico anterior."
    progress.progress(55, text="Gerando plano diário com IA…")

    with st.spinner("Gerando plano com GPT-4o…"):
        plano = gerar_plano_diario(
            nome, dados, st.session_state.plano_global, evidencias, feedback, historico
        )
        st.session_state.plano_diario = plano
    progress.progress(80, text="Salvando e enviando por email…")

    data = feedback["data"]
    vs.add_texts([
        f"NOME_USUARIO:{nome} FEEDBACK_DIARIO:{data} {json.dumps(feedback, ensure_ascii=False)}",
        f"NOME_USUARIO:{nome} PLANO_DIARIO:{data} {plano}",
    ])
    vs.save_local("memory")

    email = dados.get("email", "")
    if email and "@" in email:
        resultados = enviar_emails(
            [formatar_feedback_email(feedback), plano],
            email,
            nome,
            ["Seu Feedback Diário - FitAgente", "Seu Plano Diário de Fitness - FitAgente"],
        )
        st.session_state.email_status = resultados

    progress.progress(100, text="Concluído!")
    st.session_state.step = "plano_diario"
    st.rerun()


# STEP: PLANO DIÁRIO
elif step == "plano_diario":
    st.subheader(f"Plano do Dia — {st.session_state.nome}")
    st.success("Plano diário criado com sucesso.")

    email_status = st.session_state.get("email_status", [])
    if email_status:
        if all(email_status):
            st.success("Emails enviados com sucesso para " + st.session_state.dados_usuario.get("email", ""))
        else:
            st.warning("Houve um problema ao enviar os emails. Verifique as variáveis REMETENTE_EMAIL e REMETENTE_SENHA no arquivo .env")

    with st.expander("Ver plano diário completo", expanded=True):
        st.markdown(st.session_state.plano_diario)

    st.divider()
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Novo Check-in", use_container_width=True):
            st.session_state.feedback_diario = {}
            st.session_state.email_status = []
            st.session_state.step = "feedback"
            st.rerun()
    with col2:
        if st.button("Nova Sessão", use_container_width=True):
            reset_session()
