/**
 * Lê um cookie específico do navegador pelo nome.
 * Necessário para enviar o token CSRF nas requisições POST feitas via fetch().
 */
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== "") {
        const cookies = document.cookie.split(";");
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === `${name}=`) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

document.addEventListener("DOMContentLoaded", () => {
    const html = document.documentElement;
    const themeBtn = document.getElementById("theme-toggle");

    // =========================================================================
    // 1. MODO CLARO / ESCURO
    // =========================================================================
    const savedTheme = localStorage.getItem("theme") || "light";
    applyTheme(savedTheme);

    if (themeBtn) {
        themeBtn.addEventListener("click", () => {
            const nextTheme = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
            applyTheme(nextTheme);
            localStorage.setItem("theme", nextTheme);
        });
    }

    function applyTheme(theme) {
        html.setAttribute("data-theme", theme);
        if (themeBtn) {
            themeBtn.textContent = theme === "dark" ? "☀️ Claro" : "🌙 Escuro";
        }
    }

    // =========================================================================
    // 2. CONTROLE DE TAMANHO DE FONTE (ACESSIBILIDADE)
    // =========================================================================
    let fontSize = parseInt(localStorage.getItem("fontSize")) || 100;
    html.style.fontSize = `${fontSize}%`;

    document.getElementById("font-increase")?.addEventListener("click", () => {
        if (fontSize < 125) {
            fontSize += 10;
            updateFont();
        }
    });

    document.getElementById("font-decrease")?.addEventListener("click", () => {
        if (fontSize > 85) {
            fontSize -= 10;
            updateFont();
        }
    });

    document.getElementById("font-reset")?.addEventListener("click", () => {
        fontSize = 100;
        updateFont();
    });

    function updateFont() {
        html.style.fontSize = `${fontSize}%`;
        localStorage.setItem("fontSize", fontSize);
    }

    // =========================================================================
    // 3. PERSISTÊNCIA DA ABA ATIVA NO PAINEL DO TORNEIO (UX)
    // =========================================================================
    const tabButtons = document.querySelectorAll('#tournamentTabs button[data-bs-toggle="tab"]');
    if (tabButtons.length > 0) {
        const storageKey = `activeTab_${window.location.pathname}`;
        const savedTabTarget = sessionStorage.getItem(storageKey);

        // Restaura a última aba selecionada após recarregar a página (ex.: ao adicionar jogadores)
        if (savedTabTarget) {
            const targetBtn = document.querySelector(`#tournamentTabs button[data-bs-target="${savedTabTarget}"]`);
            if (targetBtn && window.bootstrap) {
                new bootstrap.Tab(targetBtn).show();
            }
        }

        // Salva a aba sempre que o usuário alternar entre Emparceiramentos, Classificação e Jogadores
        tabButtons.forEach((tabBtn) => {
            tabBtn.addEventListener("shown.bs.tab", (event) => {
                const target = event.target.getAttribute("data-bs-target");
                sessionStorage.setItem(storageKey, target);
            });
        });
    }

    // =========================================================================
    // 4. REGISTRO DE RESULTADOS DAS PARTIDAS VIA FETCH (AJAX)
    // =========================================================================
    const resultButtons = document.querySelectorAll(".result-btn");

    resultButtons.forEach((button) => {
        button.addEventListener("click", () => {
            const matchId = button.dataset.match;
            const result = button.dataset.result;
            const btnGroup = button.closest(".result-btn-group");
            const groupButtons = btnGroup ? btnGroup.querySelectorAll("button") : [];

            // Desabilita os botões da mesa imediatamente para evitar cliques duplos
            groupButtons.forEach((btn) => (btn.disabled = true));

            fetch(`/tournament/${matchId}/update_match`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": getCookie("csrftoken"),
                },
                body: JSON.stringify({ result: result }),
            })
                .then((response) => response.json())
                .then((data) => {
                    if (data.status === "success") {
                        updateMatchUI(matchId, data);
                    } else {
                        alert(data.error || "Erro ao registrar o resultado.");
                        groupButtons.forEach((btn) => (btn.disabled = false));
                    }
                })
                .catch((error) => {
                    console.error("Erro na requisição:", error);
                    alert("Falha de comunicação com o servidor.");
                    groupButtons.forEach((btn) => (btn.disabled = false));
                });
        });
    });

    /**
     * Atualiza o card da partida, os ratings Elo, a tabela de classificação
     * e verifica se todas as mesas da rodada já terminaram.
     */
    function updateMatchUI(matchId, data) {
        // 1. Substitui os botões de ação pelo selo de resultado confirmado
        const actionContainer = document.getElementById(`match-action-${matchId}`);
        if (actionContainer) {
            actionContainer.innerHTML = `<span class="result-confirmed">✔ Resultado: ${data.result}</span>`;
        }

        // 2. Atualiza os novos ratings Elo dos dois jogadores no card da mesa
        const whiteRatingEl = document.getElementById(`white-rating-${matchId}`);
        const blackRatingEl = document.getElementById(`black-rating-${matchId}`);
        if (whiteRatingEl) whiteRatingEl.textContent = `(${data.white_rating})`;
        if (blackRatingEl) blackRatingEl.textContent = `(${data.black_rating})`;

        // 3. Reconstrói a tabela de classificação com a nova ordem de pontos e ratings
        const standingsBody = document.getElementById("standings-body");
        if (standingsBody && Array.isArray(data.standings)) {
            standingsBody.innerHTML = "";
            data.standings.forEach((player, index) => {
                const row = document.createElement("tr");
                row.innerHTML = `
                    <td><strong>${index + 1}</strong></td>
                    <td>${player.name}</td>
                    <td class="muted-text col-rating">${player.rating}</td>
                    <td><strong>${player.points}</strong></td>
                `;
                standingsBody.appendChild(row);
            });
        }

        // 4. Destaca o botão de próxima rodada quando não restarem partidas pendentes
        checkRoundCompletion();
    }

    /**
     * Verifica se ainda existem grupos de botões pendentes na rodada atual.
     * Caso todas as mesas tenham terminado, destaca o botão de avançar rodada.
     */
    function checkRoundCompletion() {
        const remainingMatches = document.querySelectorAll(".result-btn-group").length;
        const nextRoundBtn = document.getElementById("next-round-btn");

        if (remainingMatches === 0 && nextRoundBtn) {
            nextRoundBtn.classList.add("btn-round-ready");
        }
    }

    // Executa a verificação também ao carregar a página
    checkRoundCompletion();
});