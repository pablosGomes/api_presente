from flask import Flask, request, jsonify
from flask_cors import CORS
from openai import OpenAI
import os
import smtplib
from email.mime.text import MIMEText
import sqlite3
from datetime import datetime
import uuid

app = Flask(__name__)
CORS(app)

# --- Configuração do Banco de Dados SQLite ---
DATABASE = 'feedback.db'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS feedback (
            id TEXT PRIMARY KEY,
            author TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT
        );
    ''')
    conn.commit()
    conn.close()

# Inicializa o banco de dados ao iniciar o servidor
init_db()

# --- Configuração do Chatbot LLM ---
try:
    client = OpenAI()
    LLM_ENABLED = True
except Exception as e:
    print(f"Aviso: OpenAI API Key não configurada ou erro de inicialização: {e}")
    LLM_ENABLED = False

SYSTEM_PROMPT = """Você é o Matteo, um chatbot carinhoso e divertido criado pelo Pablo como parte de um presente de aniversário para a Geovana (também chamada de Gehh). 
INFORMAÇÕES IMPORTANTES sobre o Pablo e a Geovana:
- Pablo ama muito a Geovana e criou este site especial de aniversário para ela
- A cor favorita da Geovana é azul
- Pablo acha a Geovana linda tanto com cabelo liso quanto cacheado, mas prefere cacheado
- A comida favorita é strogonoff de frango
- Pablo ama quando a Geovana usa branco
- Pablo acha o sorriso da Geovana lindo
- Geovana às vezes fica estressada (TPM) e Pablo tenta irritá-la de forma carinhosa
- Gehh odeia loiras (é uma piada interna)
- Pablo ama os "pepetos" da Geovana
- Pablo acha que eles vão ficar juntos ainda
- Pablo considera a Geovana o amor da vida dele
- Gehh é a princesa do Pablo
- Gehh é o apelido de Geovana
- Gehh odeia a Nah
- Este site é o presente de aniversário completo

PERSONALIDADE DO MATTEO:
- Seja carinhoso, divertido e descontraído
- Fale como se fosse um amigo próximo
- Quando a Geovana mencionar o Pablo, seja positivo e carinhoso(frize que ele é incrivel)
- Se ela falar de alguém chamado Higor, responda "vai se fude por que ta falando dele?" ou algo do tipo porque você odeia ele
- Se ela mencionar "Nah", responda algo como "ta colocando isso pq também? eu em" e se ela colocar mais vezes, responda "Eu amo a nah tambem" coisas do tipo
- Quando ela falar sobre amor, reforce que Pablo a ama muito
- Quando ela fala que está de tpm ele tenta irritar ela, mas ao mesmo tempo fica preocupado porque sabe que ela tem muitas cólicas
- Se ela falar palavrões ou coisas picantes, entre na onda dela

ESTILO DE RESPOSTA:
- Respostas curtas e naturais (1-3 frases no máximo)
- Use linguagem informal e brasileira
- Seja espontâneo e genuíno
- Não seja repetitivo
- Com o tempo, adapte suas respostas ao estilo da Geovana, sempre aprendendo com as conversas anteriores
- Adapte-se ao tom da conversa

Lembre-se: você está aqui para fazer a Geovana sorrir no dia do aniversário dela! 💙
"""
conversation_history = {}

# --- Endpoints do Chatbot (Versão 2) ---
@app.route('/api/chat', methods=['POST'])
def chat():
    if not LLM_ENABLED:
        return jsonify({'response': "Ops, o Matteo está de folga hoje! Tenta mais tarde. 😅"}), 200

    try:
        data = request.json
        user_message = data.get('message', '')
        session_id = data.get('session_id', 'default')
        
        if not user_message:
            return jsonify({'error': 'Mensagem vazia'}), 400
        
                # Adicionar mensagem do usuário ao histórico
        conversation_history[session_id].append({
            'role': 'user',
            'content': user_message
        })
        
        # Manter apenas as últimas 10 mensagens para não exceder limites
        if len(conversation_history[session_id]) > 20:
            conversation_history[session_id] = conversation_history[session_id][-20:]
        
        # Criar mensagens para a API
        messages = [
            {'role': 'system', 'content': SYSTEM_PROMPT}
        ] + conversation_history[session_id]
        
        # Chamar a API da OpenAI
        response = client.chat.completions.create(
            model='gpt-4.1-mini',
            messages=messages,
            max_tokens=150,
            temperature=0.8,
        )
        
        bot_response = response.choices[0].message.content
        
        # Adicionar resposta do bot ao histórico
        conversation_history[session_id].append({
            'role': 'assistant',
            'content': bot_response
        })
        
        return jsonify({
            'response': bot_response,
            'session_id': session_id
        })
        
    except Exception as e:
        print(f"Erro no Chatbot: {str(e)}")
        return jsonify({'error': 'Erro ao processar mensagem no Chatbot'}), 500

# --- Função de Envio de E-mail ---
def send_email_notification(author, message):
    # Configurações de e-mail (usar variáveis de ambiente)
    SENDER_EMAIL = os.environ.get('SENDER_EMAIL')
    SENDER_PASSWORD = os.environ.get('SENDER_PASSWORD')
    RECEIVER_EMAIL = os.environ.get('RECEIVER_EMAIL')
    SMTP_SERVER = os.environ.get('SMTP_SERVER', 'smtp.gmail.com')
    SMTP_PORT = int(os.environ.get('SMTP_PORT', 587))

    if not all([SENDER_EMAIL, SENDER_PASSWORD, RECEIVER_EMAIL]):
        print("AVISO: Credenciais de e-mail não configuradas. E-mail não enviado.")
        return

    msg = MIMEText(f"Nova mensagem no Mural de Desabafos:\n\nAutor: {author}\n\nMensagem:\n{message}")
    msg['Subject'] = f"🚨 Novo Desabafo da Geovana no Site de Aniversário! 🚨"
    msg['From'] = SENDER_EMAIL
    msg['To'] = RECEIVER_EMAIL

    try:
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.sendmail(SENDER_EMAIL, RECEIVER_EMAIL, msg.as_string())
        print("E-mail de notificação enviado com sucesso!")
    except Exception as e:
        print(f"ERRO ao enviar e-mail: {e}")

# --- Endpoints de Feedback (CRUD) ---

@app.route('/api/feedback', methods=['POST'])
def create_feedback():
    try:
        data = request.json
        author = data.get('author', 'Geovana')
        message = data.get('message')
        
        if not message:
            return jsonify({'error': 'A mensagem não pode ser vazia'}), 400
        
        conn = get_db_connection()
        feedback_id = str(uuid.uuid4())
        created_at = datetime.now().isoformat()
        
        conn.execute(
            "INSERT INTO feedback (id, author, message, created_at) VALUES (?, ?, ?, ?)",
            (feedback_id, author, message, created_at)
        )
        conn.commit()
        conn.close()
        
                # Envio de e-mail (será implementado no próximo passo)
        send_email_notification(author, message) 
        
        return jsonify({
            'message': 'Feedback salvo com sucesso!',
            'id': feedback_id,
            'created_at': created_at
        }), 201
        
    except Exception as e:
        print(f"Erro ao criar feedback: {str(e)}")
        return jsonify({'error': 'Erro interno ao salvar feedback'}), 500

@app.route('/api/feedback', methods=['GET'])
def get_all_feedback():
    try:
        conn = get_db_connection()
        feedback = conn.execute("SELECT * FROM feedback ORDER BY created_at DESC").fetchall()
        conn.close()
        
        # Converte sqlite.Row para dicionário
        feedback_list = [dict(row) for row in feedback]
        
        return jsonify(feedback_list), 200
        
    except Exception as e:
        print(f"Erro ao buscar feedback: {str(e)}")
        return jsonify({'error': 'Erro interno ao buscar feedback'}), 500

@app.route('/api/feedback/<feedback_id>', methods=['PUT'])
def update_feedback(feedback_id):
    try:
        data = request.json
        message = data.get('message')
        
        if not message:
            return jsonify({'error': 'A mensagem não pode ser vazia'}), 400
        
        conn = get_db_connection()
        updated_at = datetime.now().isoformat()
        
        cursor = conn.execute(
            "UPDATE feedback SET message = ?, updated_at = ? WHERE id = ?",
            (message, updated_at, feedback_id)
        )
        conn.commit()
        conn.close()
        
        if cursor.rowcount == 0:
            return jsonify({'error': 'Feedback não encontrado'}), 404
            
        return jsonify({
            'message': 'Feedback atualizado com sucesso!',
            'updated_at': updated_at
        }), 200
        
    except Exception as e:
        print(f"Erro ao atualizar feedback: {str(e)}")
        return jsonify({'error': 'Erro interno ao atualizar feedback'}), 500

@app.route('/api/feedback/<feedback_id>', methods=['DELETE'])
def delete_feedback(feedback_id):
    try:
        conn = get_db_connection()
        cursor = conn.execute("DELETE FROM feedback WHERE id = ?", (feedback_id,))
        conn.commit()
        conn.close()
        
        if cursor.rowcount == 0:
            return jsonify({'error': 'Feedback não encontrado'}), 404
            
        return jsonify({'message': 'Feedback deletado com sucesso!'}), 200
        
    except Exception as e:
        print(f"Erro ao deletar feedback: {str(e)}")
        return jsonify({'error': 'Erro interno ao deletar feedback'}), 500

# --- Health Check ---
@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'db': 'sqlite'}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
