import smtplib
from email.mime.text import MIMEText
import os
from dotenv import load_dotenv

REMETENTE_EMAIL = os.getenv("REMETENTE_EMAIL")
REMETENTE_SENHA = os.getenv("REMETENTE_SENHA")

def enviar_plano(conteudo_plano, email_destinatario, nome_usuario="Usuário", assunto=None):
    """
    Envia o plano de fitness por email
    
    Args:
        conteudo_plano (str): O plano gerado pelo agente
        email_destinatario (str): Email de quem vai receber
        nome_usuario (str): Nome da pessoa (opcional)
        assunto (str): Assunto personalizado do email (opcional)
    """
    try:
        corpo_email = f"""
Olá, {nome_usuario}! 👋

Seu plano de fitness personalizado está pronto:

═══════════════════════════════════════════════════════

{conteudo_plano}

═══════════════════════════════════════════════════════

💪 Bons treinos!

---
Enviado pelo Agente de Fitness
        """.strip()

        msg = MIMEText(corpo_email, 'plain', 'utf-8')
        
        msg['Subject'] = assunto or f"🎯 {nome_usuario}, seu Plano de Fitness está pronto!"
        msg['From'] = REMETENTE_EMAIL
        msg['To'] = email_destinatario

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(REMETENTE_EMAIL, REMETENTE_SENHA)
            server.send_message(msg)

        print(f"✅ Email enviado para: {email_destinatario}")
        return True

    except Exception as e:
        print(f"❌ Erro ao enviar: {e}")
        print("💡 Verifique se o email e senha de app estão corretos")
        return False
