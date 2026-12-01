# ♟ ChessManager

O **ChessManager** é uma aplicação web desenvolvida com **Python/Django**, **Bootstrap 5** e **JavaScript (Fetch API)** para a organização, arbitragem e acompanhamento de torneios de xadrez utilizando o **Sistema Suíço** e o cálculo dinâmico de **Rating Elo**.


## 📋 Funcionalidades Principais

* **Autenticação de Organizadores:** Cadastro, login e logout de árbitros/organizadores, com controle de permissões (apenas o criador do torneio pode adicionar participantes, iniciar rodadas ou registrar resultados; visitantes têm acesso em modo de leitura).
* **Gestão de Torneios e Inscritos:** Criação de campeonatos com número de rodadas configurável (1 a 15), busca por nome na página inicial e inscrição de jogadores com rating inicial personalizável (padrão: `1200`).
* **Emparceiramento pelo Sistema Suíço (`utils.py`):**
  * Agrupamento automático de jogadores por pontuação e rating sem repetir confrontos anteriores.
  * Balanceamento de cores (brancas e pretas) ao longo das rodadas.
  * Atribuição automática de *bye* (+1.0 ponto) quando há número ímpar de participantes.
  * Limitação automática do número máximo de rodadas conforme o total de inscritos para evitar confrontos repetidos.
* **Arbitragem em Tempo Real (AJAX / `fetch`):** Registro de vitórias (`1-0`, `0-1`) e empates (`½-½`) sem recarregar a página, atualizando instantaneamente os ratings Elo e reordenando a tabela de classificação.
* **Cálculo Oficial de Rating Elo:** Atualização automática da pontuação de rating após cada partida encerrada utilizando fator $K = 32$.
* **Acessibilidade e Tema:** Alternância entre **Modo Claro** e **Modo Escuro** (`localStorage`), controles de redimensionamento de fonte (`A-`, `A`, `A+`) e layout responsivo para dispositivos móveis.

---

## 🛠️ Tecnologias Utilizadas

* **Backend:** Python 3, Django
* **Frontend:** HTML5, CSS3 (Variáveis CSS / Tema Escuro), Bootstrap 5.3, JavaScript (ES6+ / Fetch API)
* **Banco de Dados:** SQLite (padrão de desenvolvimento do Django)

---


##  Como Executar Localmente

1. **Clone o repositório e acesse a pasta do projeto:**
   ```bash
   git clone <url-do-seu-repositorio>
   cd projeto-final
   ```

2. **Crie e ative um ambiente virtual (opcional, mas recomendado):**
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Linux/macOS:
   source venv/bin/activate
   ```

3. **Instale o Django:**
   ```bash
   pip install django
   ```

4. **Aplique as migrações do banco de dados:**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

5. **Inicie o servidor de desenvolvimento:**
   ```bash
   python manage.py runserver
   ```

6. **Acesse no navegador:**
   Abra `http://127.0.0.1:8000/` para criar sua conta, cadastrar um torneio, inscrever jogadores e simular as rodadas.

---

## 🔄 Fluxo de Uso de um Torneio

1. **Cadastro (`Registration`):** Crie um novo torneio e adicione os participantes na aba **Jogadores** (mínimo de 2 jogadores).
2. **Em Andamento (`In Progress`):** Clique em **Iniciar Torneio** para gerar as mesas da Rodada 1. Registre o placar de cada mesa na aba **Emparceiramentos (Mesas)** e acompanhe a classificação ao vivo na aba **Classificação**.
3. **Avanço e Encerramento (`Finished`):** Quando todas as mesas da rodada atual forem concluídas, o botão **Próxima Rodada** ficará destacado em verde para gerar os novos confrontos até o encerramento oficial do campeonato.
