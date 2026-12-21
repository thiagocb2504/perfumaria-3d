import { useRef } from 'react'
import * as THREE from 'three'
import { useFrame, useThree } from '@react-three/fiber'
import { PerspectiveCamera, View } from '@react-three/drei'
import Borrifada from './Borrifada.jsx'
import { SEQUENCIA } from './sequencia.js'
import { enquadrar } from './vitrine.js'

const CAMPO_VISAO = 40
const DISTANCIA = 7
const PERTO = 3 // até onde a mira do celular é calculada (unidades na frente do frasco)

// jato que vem para perto da câmera: gotículas mais finas (elas crescem ao chegar perto) e com mais alcance
const JATO_PESSOA = { abertura: 0.2, velocidade: 1.15, freio: 0.85, gravidade: 0.8, tamanho: 0.8, grandes: 0.04 }

// Só a borrifada em 3D (gotículas na placa de vídeo), por cima da imagem do frasco.
// O furo do bico vem medido do Blender (px da imagem) e é levado para a tela com a mesma conta da imagem.
// direcao: para onde o jato vai [x, y, z], ou 'pessoa' = vem para quem olha a tela (celular), passando
// pela esquerda: reto na câmera o cone é visto de ponta e vira uma "explosão" em volta do bico
function CenaBorrifada({ info, rolagem, celular, cor, gotas, direcao = [-1, 0, 0.12] }) {
  const size = useThree((s) => s.size)
  const controle = useRef({
    origem: new THREE.Vector3(),
    direcao: new THREE.Vector3(-1, 0, 0.12).normalize(),
    disparos: [-100, -100],
  })
  const anterior = useRef(null)

  useFrame((state) => {
    const { k, x0, y0 } = enquadrar(info, size.width, size.height, celular)
    const unidadePorPx = (2 * DISTANCIA * Math.tan(THREE.MathUtils.degToRad(CAMPO_VISAO / 2))) / size.height
    const sx = x0 + info.bico[0] * k
    const sy = y0 + info.bico[1] * k
    controle.current.origem.set((sx - size.width / 2) * unidadePorPx, (size.height / 2 - sy) * unidadePorPx, 0)
    const o = controle.current.origem
    if (direcao === 'pessoa') {
      // ponto a PERTO unidades na frente do frasco que, na tela, fica além da borda esquerda e na altura do bico
      const escala = (DISTANCIA - PERTO) / DISTANCIA
      const largura = size.width * unidadePorPx
      controle.current.direcao.set(-0.9 * largura * escala - o.x, o.y * escala - o.y, PERTO).normalize()
    }
    else controle.current.direcao.set(...direcao).normalize()
    // cada apertada no bico acontece quando a rolagem passa pelo instante dela (só descendo)
    const s = rolagem.s
    if (anterior.current !== null) {
      SEQUENCIA.disparos.forEach((d, i) => {
        if (anterior.current < d && s >= d) controle.current.disparos[i] = state.clock.elapsedTime
      })
    }
    anterior.current = s
  })

  return (
    <>
      <PerspectiveCamera makeDefault position={[0, 0, DISTANCIA]} fov={CAMPO_VISAO} />
      <Borrifada cor={cor} controle={controle} quantidade={gotas} jato={direcao === 'pessoa' ? JATO_PESSOA : undefined} />
    </>
  )
}

export default function VistaBorrifada(props) {
  return (
    <View className="vista3d" index={1}>
      <CenaBorrifada {...props} />
    </View>
  )
}
