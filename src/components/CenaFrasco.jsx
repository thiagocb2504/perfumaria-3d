import { Suspense } from 'react'
import { useThree } from '@react-three/fiber'
import { ContactShadows, Environment, Lightformer, PerspectiveCamera } from '@react-three/drei'
import Frasco from './Frasco.jsx'

// Estúdio de cada janela 3D: câmera, luzes e reflexos + o frasco com a borrifada.
// lado: fração da largura da janela onde fica o frasco (0 = centro, 0.25 = à direita).
// centroPx: no celular, altura (px, a partir do topo da janela) onde fica o centro do frasco.
export default function CenaFrasco({ frasco, rolagem, deslocamento = 0, lado = 0, alto = 0, centroPx, gotas, afastaTampa, tamanho = 1, jatoY = 0 }) {
  const viewport = useThree((s) => s.viewport)
  const altura = useThree((s) => s.size.height)
  const y = centroPx != null ? viewport.height * (0.5 - centroPx / altura) : viewport.height * alto
  const posicao = [viewport.width * lado, y]
  return (
    <>
      <PerspectiveCamera makeDefault position={[0, 0.4, 7]} fov={40} />
      <ambientLight intensity={0.3} />
      <directionalLight position={[3, 4, 3]} intensity={2} />
      <directionalLight position={[-4, 2, -3]} intensity={1} color="#c9a96e" />

      {/* reflexos: estúdio de foto feito de painéis de luz (sem baixar HDR) */}
      <Environment resolution={256} environmentIntensity={1.4}>
        <color attach="background" args={['#3a2f24']} />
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
          afastaTampa={afastaTampa}
          tamanho={tamanho}
          jatoY={jatoY}
        />
        <ContactShadows position={[posicao[0], posicao[1] - 1.3 * tamanho, 0]} opacity={0.5} scale={6} blur={2.4} far={2} frames={deslocamento ? Infinity : 1} />
      </Suspense>
    </>
  )
}
