import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, ElementClickInterceptedException
from webdriver_manager.chrome import ChromeDriverManager
import csv
import time

# ===================== CONFIGURAÇÕES =====================
CHROME_OPTIONS = webdriver.ChromeOptions()
CHROME_OPTIONS.add_experimental_option("detach", True)  # mantém o Chrome aberto após script

CSV_PRODUTOS = r"C:\Users\lucia\OneDrive\Área de Trabalho\produtos.csv"
LOG_FILE = r"C:\Users\lucia\OneDrive\Área de Trabalho\cadastro_log.csv"
LOGIN_URL = "https://dlp.hashtagtreinamentos.com/python/intensivao/login"
CADASTRO_URL = "https://dlp.hashtagtreinamentos.com/python/intensivao/cadastro/produtos"
EMAIL = "meuemail@teste.com"       # substitua pelo seu email
SENHA = "minhasenha123"            # substitua pela sua senha
MAX_WAIT = 20                       # tempo máximo de espera para elementos
RETRY_LIMIT = 3                      # número de tentativas para retry de elementos

# ===================== INICIALIZAÇÃO =====================
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=CHROME_OPTIONS)

# ===================== FUNÇÕES AUXILIARES =====================
def esperar_elemento(by, valor, timeout=MAX_WAIT):
    """
    Espera até que um elemento esteja visível na página.
    Retorna o WebElement ou None se falhar.
    """
    for attempt in range(RETRY_LIMIT):
        try:
            elemento = WebDriverWait(driver, timeout).until(
                EC.visibility_of_element_located((by, valor))
            )
            return elemento
        except TimeoutException:
            print(f"[Retry {attempt+1}/{RETRY_LIMIT}] Elemento {valor} não carregou. Tentando novamente...")
    return None

def clicar_elemento(by, valor, timeout=MAX_WAIT):
    """
    Espera até que um elemento seja clicável e clica nele.
    """
    for attempt in range(RETRY_LIMIT):
        try:
            elemento = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((by, valor))
            )
            elemento.click()
            return True
        except (TimeoutException, ElementClickInterceptedException):
            print(f"[Retry {attempt+1}/{RETRY_LIMIT}] Não foi possível clicar {valor}. Tentando novamente...")
    return False

def registrar_log(codigo, status, mensagem):
    """
    Registra uma linha no arquivo de log CSV.
    """
    with open(LOG_FILE, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([codigo, status, mensagem])

# ===================== LOGIN =====================
driver.get(LOGIN_URL)

# Espera e preenche email
email_input = esperar_elemento(By.ID, "email")
if email_input:
    email_input.send_keys(EMAIL)
else:
    print("Campo email não carregou. Abortando script.")
    driver.quit()
    exit()

# Senha
senha_input = esperar_elemento(By.ID, "password")
if senha_input:
    senha_input.send_keys(SENHA)
else:
    print("Campo senha não carregou. Abortando script.")
    driver.quit()
    exit()

# Botão de login
if not clicar_elemento(By.TAG_NAME, "button"):
    print("Botão de login não clicou. Abortando script.")
    driver.quit()
    exit()

# Espera a página principal carregar
WebDriverWait(driver, MAX_WAIT).until(EC.url_contains("intensivao"))

# ===================== LEITURA DO CSV =====================
tabela = pd.read_csv(CSV_PRODUTOS)

# ===================== PREPARAR LOG =====================
# Escreve cabeçalho apenas se o arquivo não existir
try:
    with open(LOG_FILE, 'x', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["codigo", "status", "mensagem"])
except FileExistsError:
    pass  # arquivo já existe, não sobrescreve

# ===================== LOOP DE CADASTRO =====================
for index, linha in tabela.iterrows():
    codigo = str(linha["codigo"])
    marca = str(linha["marca"])
    tipo = str(linha["tipo"])
    categoria = str(linha["categoria"])
    preco_unitario = str(linha["preco_unitario"])
    custo = str(linha["custo"])
    obs = str(linha["obs"]) if pd.notna(linha["obs"]) else ""

    try:
        driver.get(CADASTRO_URL)

        # Preenche os campos com retry
        elem = esperar_elemento(By.ID, "codigo")
        if elem:
            elem.send_keys(codigo)
        else:
            raise Exception("Campo 'codigo' não carregou")

        elem = esperar_elemento(By.ID, "marca")
        if elem:
            elem.send_keys(marca)

        elem = esperar_elemento(By.ID, "tipo")
        if elem:
            elem.send_keys(tipo)

        # Categoria select
        categoria_elem = esperar_elemento(By.ID, "categoria")
        if categoria_elem:
            Select(categoria_elem).select_by_value(categoria)

        elem = esperar_elemento(By.ID, "preco_unitario")
        if elem:
            elem.send_keys(preco_unitario)

        elem = esperar_elemento(By.ID, "custo")
        if elem:
            elem.send_keys(custo)

        if obs:
            elem = esperar_elemento(By.ID, "obs")
            if elem:
                elem.send_keys(obs)

        # Clica no botão de enviar
        if clicar_elemento(By.ID, "pgtpy-botao"):
            registrar_log(codigo, "SUCESSO", "Produto cadastrado com sucesso")
            print(f"[SUCESSO] {codigo} cadastrado")
        else:
            raise Exception("Não foi possível clicar no botão de envio")

    except Exception as e:
        registrar_log(codigo, "ERRO", str(e))
        print(f"[ERRO] {codigo} -> {e}")

# ===================== FINALIZAÇÃO =====================
print("Cadastro concluído! Verifique o log para detalhes.")
