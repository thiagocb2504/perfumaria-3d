import { Suspense } from 'react'
import { useThree } from '@react-three/fiber'
import { Environment, Lightformer, PerspectiveCamera } from '@react-three/drei'
import Frasco from './Frasco.jsx'

const CAMPO_VISAO = 40

// Estúdio de cada janela 3D: câmera, luzes e reflexos + o frasco com a borrifada.
// lado: fração da largura da janela onde fica o frasco (0 = centro, 0.25 = à direita).
// ocupa: fração máxima da largura da janela que o conjunto (bancada + frasco + tampa) pode ocupar.
// centroPx: no celular, altura (px, a partir do topo da janela) onde fica o centro do frasco.
export default function CenaFrasco({ frasco, rolagem, deslocamento = 0, lado = 0, alto = 0, centroPx, gotas, tamanho = 1, jatoY = 0, ocupa, centrarBancada }) {
  // tamanho visível (unidades da cena) no plano do frasco, calculado pela câmera desta janela:
  // distância 7, campo de visão vertical de 40°
  const size = useThree((s) => s.size)
  const altura = size.height
  const viewport = { height: 2 * 7 * Math.tan((CAMPO_VISAO / 2) * (Math.PI / 180)), width: 0 }
  viewport.width = (viewport.height * size.width) / size.height
  const y = centroPx != null ? viewport.height * (0.5 - centroPx / altura) : viewport.height * alto
  const posicao = [viewport.width * lado, y]
  return (
    <>
      <PerspectiveCamera makeDefault position={[0, 0.4, 7]} fov={CAMPO_VISAO} />
      <ambientLight intensity={0.3} />
      <directionalLight position={[3, 4, 3]} intensity={2} />
      <directionalLight position={[-4, 2, -3]} intensity={1} color="#D8C9B4" />

      {/* reflexos: estúdio de foto feito de painéis de luz (sem baixar HDR) */}
      <Environment resolution={256} environmentIntensity={1.4}>
        <color attach="background" args={['#b8a68c']} />
        <Lightformer form="rect" intensity={4} position={[0, 5, 1]} rotation-x={Math.PI / 2} scale={[8, 4, 1]} />
        <Lightformer form="rect" intensity={5} position={[-4, 0.5, 1]} rotation-y={Math.PI / 2} scale={[1.2, 6, 1]} />
        <Lightformer form="rect" intensity={3} position={[4, 0.5, 1]} rotation-y={-Math.PI / 2} scale={[1.2, 6, 1]} />
        <Lightformer form="rect" intensity={1.5} position={[0, 0.5, 6]} scale={[10, 4, 1]} />
        <Lightformer form="rect" intensity={2} color="#e8c48a" position={[0, 1, -5]} scale={[8, 5, 1]} />
      </Environment>

      <Suspense fallback={null}>
        <Frasco
          url={frasco.frasco}
          corNevoa={frasco.cor_nevoa}
          rolagem={rolagem}
          deslocamento={deslocamento}
          posicao={posicao}
          gotas={gotas}
          tamanho={tamanho}
          jatoY={jatoY}
          larguraMax={ocupa ? viewport.width * ocupa : undefined}
          centrarBancada={centrarBancada}
        />
      </Suspense>
    </>
  )
}
