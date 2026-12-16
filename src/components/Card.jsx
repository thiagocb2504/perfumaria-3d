import { notasDe } from '../data/dados.js'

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

// Card do catálogo (fase 7): foto recortada, nome, história e pirâmide olfativa.
export default function Card({ perfume, nota }) {
  const tem = nota ? notasDe(perfume).includes(nota) : true
  const revisar = perfume.a_revisar && perfume.a_revisar.length > 0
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
        <h4>
          {perfume.nome}
          {perfume.campeao && <span className="selo">campeão</span>}
        </h4>
        <p className={perfume.historia ? 'historia' : 'historia pendente'}>{perfume.historia || 'História a revisar.'}</p>
        <dl className="piramide">
          {CAMADAS.map(([k, rotulo]) => (
            <div key={k}>
              <dt>{rotulo}</dt>
              <dd>
                {perfume.piramide[k].length
                  ? perfume.piramide[k].map((n) => (
                      <span key={n} className={n === nota ? 'nota marcada' : 'nota'}>
                        {n}
                      </span>
                    ))
                  : <span className="pendente">a revisar</span>}
              </dd>
            </div>
          ))}
        </dl>
        <p className="fonte">
          Notas: <Fontes texto={perfume.fonte_notas} />
          {revisar && <span className="revisar" title={perfume.a_revisar.join(' · ')}> · a revisar</span>}
        </p>
      </div>
    </article>
  )
}
