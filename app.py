from flask import Flask, render_template, jsonify, request
from werkzeug.middleware.proxy_fix import ProxyFix
import json
import random
import os
import threading
from datetime import datetime, timezone

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_prefix=1)
QUESTIONS = []
LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
LOG_PATH = os.path.join(LOG_DIR, 'acessos.txt')
os.makedirs(LOG_DIR, exist_ok=True)
_log_lock = threading.Lock()


def carregar_prova(caminho):
    global QUESTIONS
    with open(caminho, encoding='utf-8') as f:
        try:
            QUESTIONS = json.load(f)
        except json.JSONDecodeError:
            QUESTIONS = []


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/instrucoes')
def instrucoes():
    return render_template('instrucoes.html')


@app.route('/calculadora-antenas')
def calculadora_antenas():
    return render_template('antenas.html')


@app.route('/prova-operacional')
def prova_operacional():
    carregar_prova('provas/anatel-operacional.json')
    return render_template('prova.html', questions=QUESTIONS,
                           prova_nome='Técnica e Ética Operacional')


@app.route('/prova-legislacao')
def prova_legislacao():
    carregar_prova('provas/anatel-legislacao.json')
    return render_template('prova.html', questions=QUESTIONS,
                           prova_nome='Legislação de Telecomunicações')


@app.route('/prova-eletronica')
def prova_eletrica():
    carregar_prova('provas/anatel-eletrica.json')
    return render_template('prova.html', questions=QUESTIONS,
                           prova_nome='Eletrônica e Eletricidade')


@app.route('/api/questions')
def api_questions():
    if not QUESTIONS:
        return jsonify([])
    questions = [q for q in QUESTIONS if not q.get('anulada', False)]
    random.shuffle(questions)
    for q in questions:
        if q.get('embaralhar_alternativas', False):
            random.shuffle(q['alternativas'])
    return jsonify(questions[:20])


@app.route('/api/log-acesso', methods=['POST'])
def log_acesso():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': 'Dados inválidos'}), 400

    # Uma linha JSON por envio. A mesma tentativa (sessao_id) pode aparecer
    # mais de uma vez, por exemplo ao trocar de aba: vale a última linha.
    registro = {
        'timestamp': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'sessao_id': data.get('sessao_id'),
        'prova': data.get('prova', ''),
        'concluido': bool(data.get('concluido')),
        'acertos': data.get('acertos'),
        'total': data.get('total'),
        'nota': data.get('nota'),
        'questao_abandono': data.get('questao_abandono'),
        'respostas': [
            {'numero_questao': r.get('numero_questao'), 'acertou': bool(r.get('acertou'))}
            for r in data.get('respostas', []) if isinstance(r, dict)
        ],
    }
    linha = json.dumps(registro, ensure_ascii=False) + '\n'

    with _log_lock, open(LOG_PATH, 'a', encoding='utf-8') as f:
        f.write(linha)

    return jsonify({'ok': True})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5053, debug=True)
