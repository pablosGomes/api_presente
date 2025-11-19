# Configuração para Hospedagem da API no Render

Este documento detalha o passo a passo para hospedar a API Python (\`api_presente\`) no Render como um Web Service.

## 1. Alterações no Repositório

As seguintes alterações foram feitas para compatibilidade com o Render:

*   **\`server.py\`:** O código foi ajustado para usar a variável de ambiente \`PORT\` fornecida pelo Render, garantindo que a aplicação inicie corretamente.
*   **\`Procfile\`:** Adicionado para instruir o Render sobre o comando de inicialização da aplicação: \`web: python server.py\`.

## 2. Passo a Passo para Implantação no Render

1.  **Acesse o Painel:** Vá para o seu painel do Render.
2.  **Novo Serviço:** Clique em **"New"** e selecione **"Web Service"**.
3.  **Conectar Repositório:** Conecte ao seu repositório **\`pablosGomes/api_presente\`**.
4.  **Configurações de Build:**
    *   **Name:** Escolha um nome (ex: \`presente-api\`).
    *   **Branch:** \`main\` (ou a branch que você usa para produção).
    *   **Root Directory:** (Vazio, pois a API está na raiz deste repositório).
    *   **Runtime:** Python (O Render deve detectar automaticamente).
    *   **Build Command:** \`pip install -r requirements.txt\`
    *   **Start Command:** \`python server.py\` (O Render usará o Procfile, mas é bom especificar).

## 3. Configuração da Chave de Acesso (Variáveis de Ambiente)

Sua API usa variáveis de ambiente para o OpenAI e para o envio de e-mail. **Você deve configurá-las no painel do Render** para que a API funcione corretamente.

No painel de configurações do seu Web Service no Render, vá para a seção **"Environment"** (Ambiente) e adicione as seguintes variáveis:

| Variável | Descrição |
| :--- | :--- |
| **\`OPENAI_API_KEY\`** | **CRÍTICO:** Sua chave de acesso à API do OpenAI. |
| **\`SENDER_EMAIL\`** | E-mail que será usado para enviar notificações. |
| **\`SENDER_PASSWORD\`** | Senha de aplicação/token do e-mail remetente. |
| **\`RECEIVER_EMAIL\`** | E-mail que receberá as notificações de feedback. |
| **\`SMTP_SERVER\`** | Servidor SMTP (opcional, padrão \`smtp.gmail.com\`). |
| **\`SMTP_PORT\`** | Porta SMTP (opcional, padrão \`587\`). |

**Importante sobre o SQLite:**
Sua API usa SQLite (\`feedback.db\`). O Render oferece um sistema de arquivos persistente, mas ele é limitado. Para um uso mais robusto, considere migrar para um banco de dados externo (como PostgreSQL, que o Render suporta).

Com essas configurações, sua API estará pronta para ser implantada no Render.
