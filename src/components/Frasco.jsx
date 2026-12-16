import { useMemo, useRef } from 'react'
import * as THREE from 'three'
import { useFrame } from '@react-three/fiber'
import { ContactShadows, RoundedBox, useGLTF } from '@react-three/drei'
import { rolagem as rolagemAbertura } from '../rolagem.js'
import Borrifada from './Borrifada.jsx'

// Os modelos vêm do Blender em tamanho real (metros), cada um com uma altura.
// Todos são ajustados para ALTURA unidades na cena, com a base em BASE_Y.
const ALTURA = 2.6
const BASE_Y = -1.3

// Sequência da abertura, em "segundos" de rolagem (o "s" vem da rolagem da página, via GSAP).
export const SEQUENCIA = {
  duracao: 9.9,
  desloca: [0.2, 2.4], // frasco vai para a direita, abrindo espaço para o texto à esquerda
  tiraTampa: [0.8, 3.0], // tampa sobe, faz um arco e pousa em pé na bancada
  disparos: [3.5, 4.9], // duas apertadas no bico
  poeTampa: [7.2, 9.4], // tampa volta pelo mesmo caminho e encaixa
}
const DESLOCAMENTO = 1.5 // unidades da cena para a direita
const SUBIDA_TAMPA = 0.03 // metros (modelo em tamanho real): o bastante para a tampa passar do bico
const SUAVIDADE = 5 // quanto o frasco "persegue" a rolagem (menor = mais macio e atrasado)

// 0 -> 1 entre a e b, com começo e fim bem macios (smootherstep)
function rampa(s, [a, b]) {
  const x = Math.min(1, Math.max(0, (s - a) / (b - a)))
  return x * x * x * (x * (x * 6 - 15) + 10)
}

// ponto de uma curva de Bézier cúbica (caminho da tampa)
function bezier(t, p0, p1, p2, p3) {
  const u = 1 - t
  return u * u * u * p0 + 3 * u * u * t * p1 + 3 * u * t * t * p2 + t * t * t * p3
}

/** Mede o modelo no espaço dele: caixa do conjunto (para escalar e centralizar) e caixa da tampa. */
function medir(scene, tampa) {
  scene.updateMatrixWorld(true)
  const inversa = scene.matrixWorld.clone().invert()
  const medirCaixa = (raiz) => {
    const caixa = new THREE.Box3()
    const v = new THREE.Vector3()
    const m = new THREE.Matrix4()
    raiz.traverse((o) => {
      if (!o.isMesh) return
      m.multiplyMatrices(inversa, o.matrixWorld)
      const pos = o.geometry.attributes.position
      for (let i = 0; i < pos.count; i++) caixa.expandByPoint(v.fromBufferAttribute(pos, i).applyMatrix4(m))
    })
    return caixa
  }
  const caixa = medirCaixa(scene)
  const centro = caixa.getCenter(new THREE.Vector3())
  const alt = caixa.max.y - caixa.min.y
  const largura = caixa.max.x - caixa.min.x
  const profundidade = caixa.max.z - caixa.min.z

  // tampa pousada: em pé, à direita do frasco, com a base dela na altura da bancada (y = 0)
  let destino = [0, 0]
  let larguraTampa = 0
  if (tampa) {
    const ct = medirCaixa(tampa)
    larguraTampa = ct.max.x - ct.min.x
    const folga = largura * 0.16
    destino = [largura / 2 + folga + larguraTampa / 2 - (ct.min.x + ct.max.x) / 2 + centro.x, -(ct.min.y - caixa.min.y)]
  }
  // bancada: do lado esquerdo do frasco até depois da tampa
  const margem = largura * 0.22
  const esquerda = -largura / 2 - margem
  const direita = tampa ? largura / 2 + largura * 0.16 + larguraTampa + margem : largura / 2 + margem
  return {
    escala: ALTURA / alt,
    alt,
    centro: [-centro.x, -caixa.min.y, -centro.z],
    destino,
    bancada: { x: (esquerda + direita) / 2, largura: direita - esquerda, profundidade: profundidade * 2.1 },
  }
}

/**
 * url, corNevoa: frasco e cor da borrifada.
 * rolagem: objeto { s } atualizado pela rolagem (abertura ou seção da marca).
 * deslocamento: quanto o frasco anda para a direita no começo da sequência (só na abertura).
 * posicao: [x, y] do frasco dentro da janela 3D.
 * tamanho: escala extra (1 = altura padrão); larguraMax reduz se o conjunto não couber.
 */
export default function Frasco({
  url,
  corNevoa,
  rolagem = rolagemAbertura,
  deslocamento = DESLOCAMENTO,
  posicao = [0, 0],
  gotas,
  tamanho = 1,
  jatoY = 0,
  larguraMax, // largura máxima (unidades da cena) do conjunto bancada + frasco + tampa
  centrarBancada = false, // no celular: o centro da bancada (e não o do frasco) fica em posicao
}) {
  const { scene } = useGLTF(url)

  // cópia própria (a tampa é tirada do frasco e anda sozinha)
  const { modelo, tampa, bocal, base } = useMemo(() => {
    const modelo = scene.clone(true)
    const tampa = modelo.getObjectByName('Tampa')
    const bocal = modelo.getObjectByName('Bocal')
    return { modelo, tampa, bocal, base: tampa ? tampa.position.clone() : null }
  }, [scene])
  const m = useMemo(() => medir(modelo, tampa), [modelo, tampa])
  if (tampa && tampa.parent === modelo) modelo.remove(tampa)

  const mover = useRef()
  const frasco = useRef()
  const controle = useRef({ origem: new THREE.Vector3(), direcao: new THREE.Vector3(-1, 0, 0), disparos: [-100, -100] })
  const suave = useRef(null) // posição na sequência, perseguindo a rolagem com atraso macio
  const anterior = useRef(null)
  const q = useMemo(() => new THREE.Quaternion(), [])

  useFrame((state, delta) => {
    const relogio = state.clock.elapsedTime
    if (suave.current === null) suave.current = rolagem.s
    suave.current = THREE.MathUtils.damp(suave.current, rolagem.s, SUAVIDADE, Math.min(delta, 0.1))
    const s = suave.current
    const S = SEQUENCIA

    mover.current.position.x = deslocamento * rampa(s, S.desloca)

    // tampa: 0 = encaixada, 1 = pousada na bancada (volta pelo mesmo caminho)
    const u = tampa ? rampa(s, S.tiraTampa) * (1 - rampa(s, S.poeTampa)) : 0

    // parado (tampa no lugar) o frasco balança devagar; quando a tampa sai ele fica de frente
    const balanco = Math.sin(relogio * 0.4) * 0.22 * (1 - rampa(u, [0, 0.15]))
    frasco.current.rotation.y = balanco

    if (tampa) {
      // arco: sobe reto até passar do bico, vai para o lado e desce até a bancada
      const [dx, dy] = m.destino
      const x = bezier(u, 0, 0, dx * 0.85, dx)
      const y = bezier(u, 0, SUBIDA_TAMPA * 1.6, SUBIDA_TAMPA * 1.3, dy)
      tampa.position.set(base.x + m.centro[0] + x, base.y + m.centro[1] + y, base.z + m.centro[2])
      tampa.rotation.set(0, balanco * (1 - u), -0.22 * Math.sin(Math.PI * u)) // inclina um pouco no caminho, como na mão
    }

    // bico: posição e direção do jato no mundo (o furo aponta para -X do frasco)
    if (bocal) {
      bocal.getWorldPosition(controle.current.origem)
      bocal.getWorldQuaternion(q)
      controle.current.direcao.set(-1, jatoY, 0.12).applyQuaternion(q).normalize()
    }
    // registra cada apertada quando a sequência passa pelo instante dela (só rolando para baixo)
    if (anterior.current !== null) {
      S.disparos.forEach((d, i) => {
        if (anterior.current < d && s >= d) controle.current.disparos[i] = relogio
      })
    }
    anterior.current = s
  })

  const b = m.bancada
  const t = larguraMax ? Math.min(tamanho, larguraMax / (b.largura * m.escala)) : tamanho
  const escala = m.escala * t
  const x0 = posicao[0] - (centrarBancada ? b.x * escala : 0)
  const espessura = 0.012 // metros

  return (
    <>
      <group position={[x0, posicao[1], 0]}>
        <group ref={mover}>
          <group position={[0, BASE_Y * t, 0]} scale={escala}>
            {/* bancada de pedra (marrom da paleta) onde o frasco fica e a tampa é pousada */}
            <RoundedBox args={[b.largura, espessura, b.profundidade]} radius={espessura * 0.45} smoothness={4} position={[b.x, -espessura / 2, 0]}>
              <meshStandardMaterial color="#4B463F" roughness={0.5} metalness={0} envMapIntensity={0.4} />
            </RoundedBox>
            <group ref={frasco}>
              <primitive object={modelo} position={m.centro} />
            </group>
            {tampa && <primitive object={tampa} />}
          </group>
          {/* sombra macia na bancada (acompanha a tampa) */}
          <ContactShadows
            position={[b.x * escala, BASE_Y * t + 0.004, 0]}
            scale={[b.largura * escala * 1.05, b.profundidade * escala * 1.05]}
            opacity={0.6}
            blur={2.2}
            far={ALTURA * t}
            resolution={256}
          />
        </group>
      </group>
      {/* fora do grupo do frasco: as gotículas já são calculadas na posição do mundo */}
      {bocal && <Borrifada cor={corNevoa} controle={controle} quantidade={gotas} />}
    </>
  )
}
