[English](README.md) · **Português** · [Español](README.es.md)

# Full HTML Showcase na AWS

[![Validação do laboratório S3 e CloudFront](https://github.com/guimotta11/Full-HTML-Showcase/actions/workflows/showcase-lab.yml/badge.svg?event=pull_request)](https://github.com/guimotta11/Full-HTML-Showcase/actions/workflows/showcase-lab.yml)

Adaptei dois exercícios de HTML, um ranking de filmes e um convite de aniversário, para um site estático com origem privada no S3. O CloudFront entrega o site por HTTPS. Uma CloudFront Function mapeia URLs curtas para os arquivos HTML. Usei o versionamento do S3 para testar uma atualização e restaurar a versão anterior da página inicial.

[Guia de implantação e rollback](aws-lab/README.pt-BR.md) · [PR #1](https://github.com/guimotta11/Full-HTML-Showcase/pull/1)

## Resultados dos testes na AWS

Em 30/12/2026 (UTC), implantei a stack em `us-east-2` e publiquei oito arquivos. O acesso anônimo ao S3 retornou **HTTP 403**. O CloudFront redirecionou HTTP para HTTPS com **301** e entregou as cinco páginas e as duas prévias em PNG com **HTTP 200**. Conferi as quatro rotas curtas com e sem barra final, os cinco cabeçalhos de segurança e a página personalizada de erro HTTP 404. As três consultas repetidas a `/movies` foram atendidas pelo cache.

Publiquei uma alteração temporária na página inicial e confirmei a mudança após invalidar `/` e `/index.html`. Em seguida, copiei a versão anterior do S3, invalidei novamente os dois caminhos e confirmei que ambas as URLs retornaram os mesmos bytes da página original. No navegador, testei os quatro links, o retorno à página inicial e o carregamento das duas imagens.

[Evidências](aws-lab/evidence/showcase.json)
