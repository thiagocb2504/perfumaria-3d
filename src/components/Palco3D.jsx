import { Canvas } from '@react-three/fiber'
import { View } from '@react-three/drei'

// Um único 3D (WebGL) fixo atrás da página inteira. Cada seção marca a sua "janela" com <View>,
// e só as janelas que estão na tela são desenhadas (fase 9: desempenho).
export default function Palco3D() {
  return (
    <Canvas className="palco3d" dpr={[1, 1.75]} gl={{ antialias: true, alpha: true }} eventSource={document.getElementById('root')}>
      <View.Port />
    </Canvas>
  )
}
