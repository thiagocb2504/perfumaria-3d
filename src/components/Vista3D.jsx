import { View } from '@react-three/drei'
import CenaFrasco from './CenaFrasco.jsx'

// A "janela" do frasco 3D dentro da página da casa. Fica num pacote separado (com o three.js):
// o texto e o catálogo da casa aparecem antes, e o frasco entra assim que este pacote chega.
export default function Vista3D(props) {
  return (
    <View className="vista3d" index={1}>
      <CenaFrasco {...props} />
    </View>
  )
}
