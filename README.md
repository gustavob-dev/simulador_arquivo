# Simulador de Arquivos

**O que acontece com os dados de um arquivo depois que ele é apagado?** Este simulador permite acompanhar os blocos de um arquivo antes e depois da exclusão, observar quando outra gravação reutiliza esse espaço e testar se o conteúdo original ainda pode ser recuperado.

Projeto desenvolvido na disciplina de **Sistemas Operacionais** do curso de **Sistemas de Informação da Universidade Federal do Amazonas (UFAM/ICET)**. O sistema usa um disco virtual em memória RAM. As operações afetam apenas a simulação, e os dados da sessão são descartados quando o servidor é encerrado.

## Como executar

A interface web utiliza a biblioteca padrão do Python. O grupo utilizou **Python 3.13 no Windows**.

1. No GitHub, clique em **Code → Download ZIP** e extraia o arquivo.
2. No VS Code, abra a pasta em que `main.py`, `servidor_web.py` e a pasta `web` aparecem lado a lado. Se a extração gerou duas pastas com o mesmo nome, abra a interna.
3. Abra o terminal do VS Code nessa pasta e execute:

   ```powershell
   python main.py --web
   ```

O servidor abre o simulador no navegador. Se precisar acessá-lo manualmente, use **http://127.0.0.1:8000**. Mantenha o terminal aberto durante o uso e pressione **Ctrl+C** para encerrar.

Se a porta 8000 já estiver ocupada, execute `python main.py --web --porta 8001` e abra o endereço indicado no terminal.

## As três telas

| Tela | O que você pode fazer |
| --- | --- |
| **Simulador** | Criar arquivos e pastas, ler e escrever conteúdo, alterar permissões e acompanhar os blocos no mapa do disco. Os botões e o terminal operam sobre a mesma sessão. |
| **Experimentos** | Comparar a recuperação com FAT e i-node após novas gravações e medir o custo de apagar arquivos de 1, 4 e 8 blocos. Cada rodada usa um disco virtual independente. |
| **Guia de comandos** | Buscar comandos, consultar a sintaxe e copiar exemplos. A opção **Usar no terminal** preenche o campo para você revisar o comando antes de executá-lo. |

As três telas oferecem os temas **Claro**, **Escuro** e **Sistema**, que acompanha a preferência do dispositivo.

## Demonstração rápida: apagar e recuperar um arquivo

A demonstração inicial abre no diretório `/aulas`. O arquivo `notas.txt` contém 16 bytes e ocupa os blocos **00** e **01**, de 8 bytes cada.

Com **HDD** selecionado, execute os comandos abaixo **um por vez no terminal da tela Simulador**. Observe o mapa após cada operação.

```text
info notas.txt
apagar notas.txt
mapa
recuperar notas.txt
ler notas.txt
```

Após `apagar`, os blocos **00** e **01** aparecem com o símbolo `~`: estão livres e ainda guardam o conteúdo anterior. Como nenhuma nova gravação reutilizou esses blocos, `recuperar` restaura o arquivo. A leitura final exibe `ABCDEFGHIJKLMNOP`.

Para comparar, selecione **SSD + TRIM** e apague o arquivo recuperado. Os mesmos blocos passam a aparecer como livres e vazios (`.`). Neste simulador, o TRIM limpa o conteúdo no momento da exclusão.

## Como interpretar os experimentos

### Taxa de recuperação

O eixo horizontal indica quantos arquivos novos foram gravados após a exclusão. O eixo vertical mostra a porcentagem de rodadas em que foi possível recuperar o conteúdo original.

Por exemplo, com **32 blocos, 50% de ocupação inicial, HDD e 100 repetições**, a recuperação passa de **100% com zero novas gravações** para **48% com dez novos arquivos**. Isso significa que, no último ponto, o conteúdo foi recuperado em 48 das 100 rodadas.

As curvas de **FAT** e **i-node** podem ficar sobrepostas: nesta implementação, as duas políticas usam a mesma regra de escolha dos blocos livres e são avaliadas nos mesmos cenários.

### Custo da exclusão

A tabela compara arquivos de **1, 4 e 8 blocos**. Ao selecionar **4 blocos**, por exemplo, o resultado esperado para ambas as políticas é:

| Operação simulada | Escritas de dados durante a exclusão | Blocos limpos por TRIM |
| --- | ---: | ---: |
| Exclusão simples em HDD | 0 | 0 |
| Exclusão segura em HDD | 4 | 0 |
| Exclusão simples em SSD | 0 | 4 |

Na exclusão segura, o simulador sobrescreve cada bloco antes de liberá-lo. Por isso, ao passar de 4 para 8 blocos, o número de escritas também passa de 4 para 8. A coluna **Tempo** informa a duração média da operação no simulador, em milissegundos.

## Onde encontrar a implementação

| Arquivo ou pasta | Responsabilidade |
| --- | --- |
| `main.py` | Ponto de entrada para a interface web, a interface desktop e o terminal. |
| `servidor_web.py` | Entrega as páginas, gerencia a sessão e conecta as ações do navegador ao núcleo Python. |
| `disco.py` | Representa o disco virtual, seus blocos e os contadores de operações. |
| `sistema_arquivos.py` | Implementa as operações de arquivos, diretórios, permissões, exclusão e recuperação. |
| `politicas/` | Contém as implementações de alocação por FAT e i-node. |
| `comados/terminal.py` | Interpreta os comandos do simulador. O nome da pasta no projeto é `comados`. |
| `experimentos.py` | Executa as rodadas e calcula as taxas de recuperação e os custos de exclusão. |
| `web/` | Contém as páginas HTML, os estilos, os temas e o JavaScript da interface. |
| `testes/` | Reúne os testes automatizados do simulador e do servidor web. |

## Testes automatizados

Na pasta que contém `main.py`, execute:

```powershell
python -m unittest discover -s testes -p "teste_*.py" -v
```

## Equipe

- Adriano Monteiro Rolim
- Letícia Samara Paz da Silva
- Luan Hideki Oda Nogueira
- Luiz Gustavo Barros da Silva

**Professor:** Dr. Rallyson dos Santos Ferreira  
**Disciplina:** Sistemas Operacionais   
**Instituição:** Universidade Federal do Amazonas · Instituto de Ciências Exatas e Tecnologia · Itacoatiara, AM
