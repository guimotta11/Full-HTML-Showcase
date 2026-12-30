[English](README.md) · **Português** · [Español](README.es.md)

# Guia de implantação e rollback

[README do repositório](../README.pt-BR.md) · [PR #1](https://github.com/guimotta11/Full-HTML-Showcase/pull/1)

Execute os comandos na raiz do repositório com Python 3.10+, boto3 e AWS CLI v2. Selecione uma conta dedicada ao laboratório e confira a identidade. Use o mesmo perfil e a mesma região em todos os comandos. O laboratório exige permissões de CloudFormation, S3 e CloudFront para criar recursos, consultar, publicar, invalidar o cache e remover os recursos.

```sh
python -m pip install boto3
aws sts get-caller-identity
```

O bucket S3 bloqueia o acesso público, usa criptografia no servidor e mantém versões dos objetos. O CloudFront assina as requisições com Origin Access Control (OAC). A política do bucket permite a leitura por essa distribuição. Uma função executada na requisição do visitante reescreve quatro rotas, com ou sem barra final. O CloudFront redireciona HTTP para HTTPS e aplica cabeçalhos de segurança. Arquivos ausentes retornam uma página personalizada com HTTP 404, inclusive quando a origem privada responde 403.

## Implantar e publicar

```sh
aws cloudformation validate-template --template-body file://aws-lab/template.yaml --region us-east-2
aws cloudformation deploy --template-file aws-lab/template.yaml --stack-name full-html-showcase --region us-east-2
```

O script publica as cinco páginas, a página de erro e duas prévias em PNG. Depois, invalida o cache da distribuição. Aguarde a conclusão da implantação do CloudFront. Ao ativar o versionamento pela primeira vez, reserve até 15 minutos para a propagação da mudança no S3 antes de gravar objetos.

```sh
python aws-lab/showcase.py publish --stack-name full-html-showcase --region us-east-2
```

## Testar o site e restaurar a página inicial

Execute o teste em uma implantação dedicada. O script verifica a origem privada, os cabeçalhos de segurança, os acertos de cache, o conteúdo das páginas e as imagens. Ele publica uma alteração temporária em `index.html`, invalida `/` e `/index.html` e confere o novo conteúdo. Em seguida, copia a versão original do S3 para torná-la a versão atual, invalida os dois caminhos novamente e compara a página restaurada byte a byte. O relatório JSON omite os identificadores da conta e dos recursos.

```sh
python aws-lab/showcase.py test --stack-name full-html-showcase --region us-east-2
```

## Resultados dos testes na AWS

Em 30/12/2026 (UTC), implantei a stack em `us-east-2` e publiquei oito arquivos. O acesso anônimo ao S3 retornou **HTTP 403**. O CloudFront redirecionou HTTP para HTTPS com **301** e entregou as cinco páginas e as duas prévias em PNG com **HTTP 200**. Conferi as quatro rotas curtas com e sem barra final, os cinco cabeçalhos de segurança e a página personalizada de erro HTTP 404. As três consultas repetidas a `/movies` foram atendidas pelo cache.

Publiquei uma alteração temporária na página inicial e confirmei a mudança após invalidar `/` e `/index.html`. Em seguida, copiei a versão anterior do S3, invalidei novamente os dois caminhos e confirmei que ambas as URLs retornaram os mesmos bytes da página original. No navegador, testei os quatro links, o retorno à página inicial e o carregamento das duas imagens.

[Evidências](evidence/showcase.json) · [PR #1](https://github.com/guimotta11/Full-HTML-Showcase/pull/1)

## Remover recursos

O comando de limpeza remove permanentemente todas as versões e os marcadores de exclusão do bucket de laboratório. Use apenas a stack dedicada aos testes. Aguarde a exclusão da distribuição antes de conferir o status final no CloudFormation.

```sh
python aws-lab/showcase.py empty --stack-name full-html-showcase --region us-east-2
aws cloudformation delete-stack --stack-name full-html-showcase --region us-east-2
aws cloudformation wait stack-delete-complete --stack-name full-html-showcase --region us-east-2
```
