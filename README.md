# Agente IA de Segurança do Trabalho

Projeto do Challenger ONE Alura IA for Tech. O agente responde perguntas sobre
Segurança do Trabalho usando documentos locais, busca vetorial FAISS e uma
interface de chat em Streamlit.

## Funcionalidades

- Ingestão de arquivos PDF e TXT presentes em `data/`.
- Extração por página e metadados de arquivo, tipo e origem.
- Divisão em chunks e indexação com embeddings Hugging Face no FAISS.
- Recuperação semântica com filtro de relevância.
- Geração opcional por Hugging Face usando `HF_TOKEN`.
- Fallback transparente para os trechos recuperados quando não há LLM configurado.
- Exibição das fontes consultadas, página e relevância.
- Busca web opcional via DuckDuckGo para complementar a resposta.
- Feedback do usuário, tempo de resposta e logs em `logs/interactions.jsonl`.
- Filtro de escopo: perguntas fora de Segurança do Trabalho são recusadas antes da busca.

## Instalação

Use Python 3.14 ou uma versão compatível com as dependências do ambiente:

```powershell
python -m pip install -r requirements.txt
```

Para habilitar a geração por LLM, copie `.env.example` para `.env` e preencha
`HF_TOKEN`. Sem token, o sistema continua funcionando em modo extrativo.

## Indexação

Coloque os documentos PDF ou TXT em `data/` e execute:

```powershell
python src/ingestion.py
```

O índice será salvo em `vector_db/faiss_index/`. Execute novamente sempre que
adicionar, remover ou atualizar documentos.

## Execução

```powershell
python -m streamlit run src/app.py
```

Abra `http://localhost:8501`. A opção de complementar com a web fica na barra
lateral. As fontes externas não substituem a verificação de normas oficiais.
O arquivo `.streamlit/config.toml` desativa o watcher de arquivos para evitar
avisos de módulos opcionais do `transformers` que não são usados pelo projeto.

## Validação realizada

- A ingestão local carregou 830 páginas de PDF e 1 arquivo TXT.
- O índice FAISS foi validado com busca semântica.
- A aplicação Streamlit respondeu com HTTP 200 em execução local.
- Não há suíte automatizada configurada neste momento.

## Arquitetura

`data/` -> `src/ingestion.py` -> embeddings -> `vector_db/faiss_index/` ->
`src/app.py` -> resposta, fontes, feedback e log.

## Evidências de execução

Os prints abaixo devem mostrar o agente funcionando. Salve as imagens em
`docs/screenshots/` usando estes nomes:

### Chat respondendo sobre Segurança do Trabalho

![Chat do agente respondendo uma pergunta sobre EPI](docs/screenshots/Captura%20de%20tela%202026-08-21%20140247.png)

### Fontes consultadas

![Fontes com arquivo e página](docs/screenshots/Captura%20de%20tela%202026-08-21%20140303.png)

### Execução publicada na OCI

![Agente funcionando na OCI](docs/screenshots/func_OCI.png)

### Bloqueio de pergunta fora do escopo

![Recusa de pergunta fora de Segurança do Trabalho](docs/screenshots/Captura%20de%20tela%202026-08-21%20143639.png)

### Como capturar os prints

1. Inicie o app com `python -m streamlit run src/app.py`.
2. Abra `http://localhost:8501`.
3. Pergunte `Quais EPIs são recomendados?` e capture o chat e as fontes.
4. Pergunte `Qual a previsão do tempo?` e capture a mensagem de escopo.
5. Salve os arquivos PNG nos caminhos indicados acima.

Para a entrega final, repita as capturas após o deploy na OCI. O requisito do
desafio pede evidência da execução em nuvem, não apenas da execução local.

## Entrega do desafio

O projeto está preparado para a publicação, mas ainda requer ações externas:

- criar e publicar este projeto em um repositório público do GitHub;
- realizar o deploy usando pelo menos um serviço da OCI;
- adicionar neste README uma captura de tela ou vídeo da execução em nuvem;
- configurar logs e armazenamento de produção conforme o serviço escolhido.

Esses itens dependem de uma conta OCI, credenciais e URL de publicação, que não
fazem parte deste workspace local.

## Deploy na OCI

O projeto inclui um `Dockerfile` para publicação como imagem no OCI Container
Registry (OCIR) e execução em OCI Container Instances ou OCI Compute.

### 1. Construir e testar a imagem localmente

```powershell
docker build -t challenger-one-seguranca:latest .
docker run --rm -p 8501:8501 challenger-one-seguranca:latest
```

Abra `http://localhost:8501` e confirme o funcionamento antes de publicar.

### 2. Publicar no OCIR

No console OCI, crie um repositório privado no Container Registry e obtenha o
endpoint no formato `<regiao>.ocir.io`. Crie um Auth Token em Identity > Users
> Auth Tokens e faça login sem colocar o token em arquivos ou no Git:

```powershell
docker login <regiao>.ocir.io
docker tag challenger-one-seguranca:latest <regiao>.ocir.io/<namespace>/challenger-one-seguranca:latest
docker push <regiao>.ocir.io/<namespace>/challenger-one-seguranca:latest
```

### 3. Executar na OCI

Crie uma Container Instance usando a imagem do OCIR, libere a porta `8501` e
configure a variável `HF_TOKEN` somente no campo de variáveis/segredos da OCI,
se a geração por LLM for desejada. Não é necessário configurar token para o
modo extrativo local.

Aplicação publicada: http://163.176.26.106:8501/

Copie a URL pública da instância, teste o chat e registre uma captura de tela
ou vídeo da execução em nuvem em `docs/screenshots/`. Depois atualize esta
seção com a URL publicada e faça um novo commit.