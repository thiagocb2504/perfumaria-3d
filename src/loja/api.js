import { useCallback, useEffect, useState } from 'react'

export class ErroApi extends Error {
  constructor(status, corpo) {
    super(corpo?.mensagem || 'A loja está fora do ar. Tente de novo em instantes.')
    this.status = status
    this.codigo = corpo?.erro || 'fora_do_ar'
    this.corpo = corpo || {}
  }
}

export async function api(caminho, { metodo = 'GET', corpo, sinal } = {}) {
  let resposta
  try {
    resposta = await fetch(`/api${caminho}`, {
      method: metodo,
      signal: sinal,
      headers: metodo === 'GET' ? undefined : { 'content-type': 'application/json' },
      body: corpo === undefined ? undefined : JSON.stringify(corpo),
    })
  } catch (e) {
    if (e.name === 'AbortError') throw e
    throw new ErroApi(0)
  }
  const dados = await resposta.json().catch(() => null)
  if (!resposta.ok || !dados) throw new ErroApi(resposta.status, dados)
  return dados
}

// Busca dados e guarda os anteriores enquanto os novos chegam (a tela não pisca ao filtrar).
// caminho null = não busca.
export function useDados(caminho) {
  const [estado, setEstado] = useState({ dados: null, erro: null, de: null })
  const [vez, setVez] = useState(0)
  useEffect(() => {
    if (!caminho) return
    const controle = new AbortController()
    api(caminho, { sinal: controle.signal }).then(
      (dados) => setEstado({ dados, erro: null, de: caminho }),
      (erro) => erro.name !== 'AbortError' && setEstado({ dados: null, erro, de: caminho }),
    )
    return () => controle.abort()
  }, [caminho, vez])
  const trocar = useCallback((dados) => setEstado({ dados, erro: null, de: caminho }), [caminho])
  return {
    dados: estado.dados,
    erro: estado.erro,
    carregando: Boolean(caminho) && estado.de !== caminho,
    recarregar: () => setVez((v) => v + 1),
    trocar,
  }
}
