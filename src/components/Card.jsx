import { notasDe } from '../data/dados.js'
import { LOJA_ATIVA } from '../loja/ativa.js'
import { reais } from '../loja/formato.js'

const CAMADAS = [
  ['topo', 'Topo'],
  ['coracao', 'Coração'],
  ['fundo', 'Fundo'],
]

// "Fragrantica: https://... | Site oficial: https://..." -> links curtos
function Fontes({ texto }) {
  if (!texto || texto === 'a revisar') return <span className="pendente">a revisar</span>
  return texto.split('|').map((parte, i) => {
    const [nome, ...resto] = parte.split(':')
    const url = resto.join(':').trim()
    return (
      <span key={i}>
        {i > 0 && ' · '}
        {url.startsWith('http') ? (
          <a href={url} target="_blank" rel="noreferrer">
            {nome.trim()}
          </a>
        ) : (
          parte.trim()
        )}
      </span>
    )
  })
}

// Card do catálogo: foto recortada à esquerda; à direita, em blocos fixos,
// cabeçalho (número + nome), história, pirâmide olfativa e fontes sempre no rodapé.
export default function Card({ perfume, nota, numero, preco }) {
  const tem = nota ? notasDe(perfume).includes(nota) : true
  // aviso só quando as próprias notas ainda precisam de conferência (outras observações ficam nos dados)
  const revisar = Boolean(perfume.revisar_notas)
  // sem pirâmide oficial nem no Fragrantica: uma linha só, sem inventar topo/coração/fundo
  const camadas = perfume.sem_piramide ? [['coracao', 'Notas']] : CAMADAS
  return (
    <article className={`card ${nota ? (tem ? 'destaque' : 'apagado') : ''}`}>
      <div className="card-foto">
        {perfume.foto ? (
          <img src={perfume.foto} alt={`Frasco de ${perfume.nome}`} loading="lazy" decoding="async" />
        ) : (
          <span className="sem-foto">foto a revisar</span>
        )}
      </div>
      <div className="card-texto">
        <header className="card-topo">
          <p className="card-rotulo">
            <span>Nº {String(numero).padStart(2, '0')}</span>
            {perfume.campeao && <span className="selo">Campeão de vendas</span>}
          </p>
          <h4>{perfume.nome}</h4>
        </header>

        <p className={perfume.historia ? 'historia' : 'historia pendente'}>{perfume.historia || 'História a revisar.'}</p>

        <section className="card-notas">
          <h5>{perfume.sem_piramide ? 'Notas olfativas' : 'Pirâmide olfativa'}</h5>
          <dl className="piramide">
            {camadas.map(([k, rotulo]) => (
              <div key={k}>
                {!perfume.sem_piramide && <dt>{rotulo}</dt>}
                <dd>
                  {perfume.piramide[k].length ? (
                    perfume.piramide[k].map((n, i) => (
                      <span key={n}>
                        {i > 0 && <span className="separador" aria-hidden="true"> · </span>}
                        <span className={n === nota ? 'nota marcada' : 'nota'}>{n}</span>
                      </span>
                    ))
                  ) : (
                    <span className="pendente">a revisar</span>
                  )}
                </dd>
              </div>
            ))}
          </dl>
        </section>

        {LOJA_ATIVA && (
          <a className="card-comprar" href={`#/perfume/${perfume.slug}`}>
            <span>{preco ? `a partir de ${reais(preco)}` : 'Tamanhos e preços'}</span>
            <strong>Comprar</strong>
          </a>
        )}

        <footer className="fonte">
          Fontes das notas: <Fontes texto={perfume.fonte_notas} />
          {revisar && <span className="revisar" title={perfume.revisar_notas}> · a revisar</span>}
        </footer>
      </div>
    </article>
  )
}
