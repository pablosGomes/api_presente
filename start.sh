#!/bin/bash

# Script para iniciar o servidor da API do chatbot

echo "🚀 Iniciando servidor da API do Matteo..."

# Verificar se as dependências estão instaladas
if ! python3 -c "import flask" 2>/dev/null; then
    echo "📦 Instalando dependências..."
    pip3 install -r requirements.txt
fi

# Verificar se a chave da OpenAI está configurada
if [ -z "$OPENAI_API_KEY" ]; then
    echo "⚠️  AVISO: OPENAI_API_KEY não está configurada!"
    echo "   O chatbot funcionará em modo fallback (respostas básicas)"
    echo ""
fi

# Iniciar o servidor
echo "✅ Servidor iniciado em http://localhost:5000"
python3 server.py
