import json
from django.shortcuts import render, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import IntegrityError
from django.http import HttpResponseRedirect, JsonResponse, HttpResponseForbidden
from django.urls import reverse

from .models import User, Tournament, Player, Match
from .utils import calculate_elo, generate_round_pairings


def index(request):
    """Exibe a página inicial com lista de torneios e busca por nome."""
    query = request.GET.get("q", "").strip()
    tournaments = Tournament.objects.all()

    # Filtra os torneios pelo termo pesquisado, se houver
    if query:
        tournaments = tournaments.filter(name__icontains=query)

    tournaments = tournaments.order_by("-date")

    return render(request, "tournaments/index.html", {
        "tournaments": tournaments,
        "query": query
    })


def login_view(request):
    """Autentica o árbitro/organizador no sistema."""
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return HttpResponseRedirect(reverse("index"))
        else:
            return render(request, "tournaments/login.html", {
                "message": "Nome de usuário e/ou senha inválidos."
            })

    return render(request, "tournaments/login.html")


def logout_view(request):
    """Encerra a sessão do usuário atual."""
    logout(request)
    return HttpResponseRedirect(reverse("index"))


def register(request):
    """Cria uma nova conta de organizador e realiza o login automático."""
    if request.method == "POST":
        username = request.POST["username"]
        email = request.POST["email"]
        password = request.POST["password"]
        confirmation = request.POST["confirmation"]

        if password != confirmation:
            return render(request, "tournaments/register.html", {
                "message": "As senhas devem coincidir."
            })

        try:
            user = User.objects.create_user(username, email, password)
            user.save()
        except IntegrityError:
            return render(request, "tournaments/register.html", {
                "message": "Nome de usuário já está em uso."
            })

        login(request, user)
        return HttpResponseRedirect(reverse("index"))

    return render(request, "tournaments/register.html")


@login_required
def create_tournament(request):
    """Cria um novo torneio vinculado ao usuário autenticado."""
    if request.method != "POST":
        return render(request, "tournaments/create_tournament.html")

    name = request.POST.get("name", "").strip()
    rounds_raw = request.POST.get("rounds", "5").strip()

    if name:
        # Valida o número de rodadas entre 1 e 15 (padrão: 5)
        rounds = int(rounds_raw) if rounds_raw.isdigit() else 5
        if not 1 <= rounds <= 15:
            rounds = 5

        tournament = Tournament.objects.create(
            name=name,
            rounds=rounds,
            organizer=request.user
        )
        return HttpResponseRedirect(reverse("tournament_detail", args=(tournament.id,)))

    return render(request, "tournaments/create_tournament.html")


def tournament_detail(request, tournament_id):
    """Exibe o painel completo do torneio: emparceiramentos, classificação e jogadores."""
    tournament = get_object_or_404(Tournament, pk=tournament_id)
    players = tournament.players.all().order_by("name")
    standings = tournament.players.all().order_by("-points", "-rating")
    matches = tournament.matches.filter(round_number=tournament.current_round)

    return render(request, "tournaments/tournament_detail.html", {
        "tournament": tournament,
        "players": players,
        "standings": standings,
        "matches": matches,
        "is_organizer": request.user == tournament.organizer,
        "is_registration": tournament.status == Tournament.Choice.REGISTRATION,
        "is_in_progress": tournament.status == Tournament.Choice.IN_PROGRESS,
    })


@login_required
def add_player(request, tournament_id):
    """Inscreve um jogador no torneio enquanto o status estiver em fase de registro."""
    tournament = get_object_or_404(Tournament, pk=tournament_id)

    if request.user != tournament.organizer:
        return HttpResponseForbidden("Acesso negado")

    if tournament.status != Tournament.Choice.REGISTRATION:
        return HttpResponseRedirect(reverse("tournament_detail", args=(tournament.id,)))

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        rating_raw = request.POST.get("rating", "1200").strip()

        if name:
            rating = int(rating_raw) if rating_raw.isdigit() else 1200
            Player.objects.create(
                tournament=tournament,
                name=name,
                rating=rating
            )

    return HttpResponseRedirect(reverse("tournament_detail", args=(tournament.id,)))


@login_required
def next_round(request, tournament_id):
    """Inicia o torneio, avança para a próxima rodada ou encerra a competição."""
    tournament = get_object_or_404(Tournament, pk=tournament_id)

    # Apenas o organizador via POST pode controlar o avanço das rodadas
    if request.user != tournament.organizer or request.method != "POST":
        return HttpResponseForbidden("Acesso negado")

    # Fase 1: Inicia o torneio e gera os confrontos da Rodada 1
    if tournament.status == Tournament.Choice.REGISTRATION:
        if tournament.players.count() >= 2:
            tournament.status = Tournament.Choice.IN_PROGRESS
            tournament.save()
            generate_round_pairings(tournament)

    # Fase 2: Avança de rodada apenas se não houver partidas pendentes na rodada atual
    elif tournament.status == Tournament.Choice.IN_PROGRESS:
        has_pending = tournament.matches.filter(
            round_number=tournament.current_round,
            result=Match.Result.PENDING
        ).exists()

        if not has_pending:
            if tournament.current_round < tournament.rounds:
                tournament.current_round += 1
                tournament.save()
                generate_round_pairings(tournament)
            else:
                tournament.status = Tournament.Choice.FINISHED
                tournament.save()

    return HttpResponseRedirect(reverse("tournament_detail", args=(tournament.id,)))


@login_required
def update_match(request, match_id):
    """Endpoint JSON (API) para registrar o resultado de uma mesa e recalcular ratings Elo."""
    if request.method != "POST":
        return JsonResponse({"error": "Método inválido. Use POST."}, status=405)

    match = get_object_or_404(Match, pk=match_id)

    if request.user != match.tournament.organizer:
        return JsonResponse({"error": "Acesso negado."}, status=403)

    # Impede alterar partidas já finalizadas ou de torneios encerrados
    if match.result != Match.Result.PENDING or match.tournament.status != Tournament.Choice.IN_PROGRESS:
        return JsonResponse({"error": "Esta partida já foi finalizada."}, status=400)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON inválido."}, status=400)

    result = data.get("result")
    if result not in ["1-0", "0-1", "0.5-0.5"]:
        return JsonResponse({"error": "Resultado inválido."}, status=400)

    # Salva o placar da partida
    match.result = result
    match.save()

    # Atualiza os pontos dos jogadores conforme o resultado
    white = match.white_player
    black = match.black_player

    if result == "1-0":
        white.points += 1.0
    elif result == "0-1":
        black.points += 1.0
    else:
        white.points += 0.5
        black.points += 0.5

    # Recalcula os novos ratings Elo e salva ambos no banco
    white.rating, black.rating = calculate_elo(white.rating, black.rating, result)
    white.save()
    black.save()

    # Monta a classificação atualizada para o JavaScript redesenhar a tabela
    standings = match.tournament.players.all().order_by("-points", "-rating")
    standings_data = [
        {
            "name": player.name,
            "points": player.points,
            "rating": player.rating
        }
        for player in standings
    ]

    return JsonResponse({
        "status": "success",
        "result": match.result,
        "white_rating": white.rating,
        "black_rating": black.rating,
        "standings": standings_data,
    })


def contact(request):
    """Processa o envio do formulário de contato da página inicial."""
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        messages.success(request, f"Obrigado, {name}! Sua mensagem foi enviada com sucesso.")
    return HttpResponseRedirect(reverse("index") + "#contato")