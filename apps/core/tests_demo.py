"""Demonstração pública (DEMO=True): aviso, login de teste, senhas e arquivos enviados."""

import io

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.alunos.models import Aluno, TipoAdaptacao
from apps.contas.models import Usuario
from apps.core.context_processors import LOGIN_DE_TESTE
from apps.materiais.models import Material


class DemonstracaoPublicaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("popular_demo", "--publica", stdout=io.StringIO())
        cls.professor = Usuario.objects.get(email=LOGIN_DE_TESTE["email"])

    def test_so_o_professor_de_teste_tem_senha(self):
        self.assertTrue(self.client.login(username=LOGIN_DE_TESTE["email"], password=LOGIN_DE_TESTE["senha"]))
        for usuario in Usuario.objects.exclude(pk=self.professor.pk):
            self.assertFalse(usuario.has_usable_password(), usuario.email)
        self.assertFalse(self.professor.is_staff)

    def test_rodar_de_novo_nao_devolve_a_senha_das_outras_contas(self):
        call_command("popular_demo", "--publica", stdout=io.StringIO())
        self.assertFalse(Usuario.objects.get(email="coordenacao@escola.com").has_usable_password())

    def test_aviso_e_login_so_aparecem_na_demonstracao(self):
        entrar = reverse("contas:entrar")
        self.assertNotContains(self.client.get(entrar), LOGIN_DE_TESTE["senha"])
        with override_settings(DEMO=True):
            self.assertContains(self.client.get(entrar), LOGIN_DE_TESTE["senha"])
            self.client.force_login(self.professor)
            self.assertContains(self.client.get(reverse("painel:painel")), "Demonstração com dados fictícios")
        self.assertNotContains(self.client.get(reverse("painel:painel")), "Demonstração com dados fictícios")

    @override_settings(DEMO=True)
    def test_o_arquivo_enviado_nao_fica_guardado(self):
        self.client.force_login(self.professor)
        dados = {
            "aluno": Aluno.objects.get(nome="Ana Beatriz").pk,
            "origem": "arquivo",
            "arquivo": SimpleUploadedFile("vulcoes.txt", "Vulcões soltam lava. A lava é rocha derretida.".encode()),
            "tipo": TipoAdaptacao.objects.get(slug="simples").pk,
        }
        self.client.post(reverse("materiais:adaptar"), dados)
        material = Material.objects.latest("pk")
        self.assertIn("rocha derretida", material.texto_extraido)
        self.assertFalse(material.arquivo)
