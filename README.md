# Automation Review Lab

Projeto de estudo desenvolvido com assistência de IA.

Material para praticar Python, validação e revisão de automações. Não é experiência profissional,
não reproduz sistemas de terceiros e não constitui avaliação de contratação.
Nenhuma API, rede, credencial, dado real ou modelo de linguagem é usado.

## Executar

Python 3.10+, apenas biblioteca padrão.

```sh
python review.py fixtures/demo.json
python -m unittest discover -s tests -v
```

O fixture fictício simula dois passos: validação e comparação, com uma
falha transitória. Saída esperada: REVIEW_REQUIRED, 450 ms simulados, três
tentativas registradas. Exit code 0 significa que o roteiro passou na
validação, **nunca aprovação para execução**; 2 significa bloqueio.

## Contrato e limites

- Plano contém identificador e 1 a 5 etapas; IDs únicos, operações de uma
  lista permitida, até três tentativas por etapa, limite de 64 KiB.
- Um sucesso precisa de evidência com identificador único, operação,
  registro compatível e marcador booleano true. Falhas não carregam
  evidência. Os campos são declarações do fixture, não prova independente.
- A primeira passagem valida o roteiro inteiro. A segunda percorre
  resultados simulados, retenta apenas falha transitória, para em falha
  permanente ou esgotamento, contabiliza até 1000 ms simulados.
- Mesmo sucesso exige revisão humana explícita. O programa não executa
  comandos, ferramentas ou ações externas; não há botão de aprovação.
- O orçamento de tempo é um modelo determinístico, **não** mede relógio de
  parede nem cancela execução real. Evidência simulada não autentica origem.
  Uma versão real exigiria autenticação, RBAC, assinatura ou verificação
  externa, políticas de dados, monitoramento, cancelamento e avaliação.

## Exercícios próprios (60–90 min)

1. Adicionar etapa de revisão de proveniência, com fixture de referência
   inválida e teste que falha antes da correção.
2. Definir como rejeitar tentativas roteirizadas após o primeiro sucesso e
   escrever teste específico. Explicar por que evitar reexecução importa.
3. Experimentar limites 500/1000 ms e registrar taxas de bloqueio em
   10 fixtures próprios; não inferir desempenho de LLM.
4. Explicar em suas palavras o que a evidência comprova e o que não
   comprova. Criar commit próprio e descrever o caso de teste.
