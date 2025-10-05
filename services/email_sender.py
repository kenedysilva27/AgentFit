import smtplib
from email.mime.text import MIMEText


REMETENTE_EMAIL = "kenedy0017@gmail.com" 
REMETENTE_SENHA = "napw xvun pfke orid"  

def enviar_plano(conteudo_plano, email_destinatario, nome_usuario="Usuário"):
    """
    Envia o plano de fitness por email
    
    Args:
        conteudo_plano (str): O plano gerado pelo agente
        email_destinatario (str): Email de quem vai RECEBER
        nome_usuario (str): Nome da pessoa (opcional)
    """
    
    try:
        # Criar o email
        msg = MIMEText(f"""
Olá, {nome_usuario}! 👋

Seu plano de fitness personalizado está pronto:

═══════════════════════════════════════════════════════

{conteudo_plano}

═══════════════════════════════════════════════════════

💪 Bons treinos!

---
Enviado pelo Agente de Fitness 🤖
        """.strip(), 'plain', 'utf-8')
        
        msg['Subject'] = f"🎯 {nome_usuario}, seu Plano de Fitness está pronto!"
        msg['From'] = REMETENTE_EMAIL
        msg['To'] = email_destinatario
        
        # Enviar via Gmail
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

# Teste rápido
if __name__ == "__main__":
    # Testar se está funcionando
    plano_teste = "Teste do sistema de email\n- Fazer 10 flexões\n- Correr 5 minutos"
    
    print("🧪 Testando envio de email...")
    
    # Usar seu próprio email para testar
    meu_email = input("Digite seu email para teste: ")
    
    if enviar_plano(plano_teste, meu_email, "Teste"):
        print("🎉 Sistema funcionando!")
    else:
        print("🔧 Verifique as configurações")
