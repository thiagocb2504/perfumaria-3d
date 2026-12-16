// Os 11 frascos campeões (fase 3): modelos feitos no Blender, em ordem alfabética de marca.
// cor_nevoa (fase 4): cor da borrifada, tirada do vidro, do líquido ou do metal de cada frasco.
// Cada GLB tem os nós "Tampa" (sai antes do borrifo) e "Bocal" (furo do bico, de onde sai o jato).
import { asset } from './asset.js'

const LISTA = [
  { id: 'amouage', marca: 'Amouage', nome: 'Jubilation 40', url: '/models/amouage_jubilation40.glb', cor_nevoa: '#e3c27a' },
  { id: 'bdk', marca: 'BDK Parfums', nome: 'Gris Charnel', url: '/models/bdk_grischarnel.glb', cor_nevoa: '#e8d0ca' },
  { id: 'byredo', marca: 'Byredo', nome: "Rose of No Man's Land", url: '/models/byredo_rose.glb', cor_nevoa: '#f0e2bd' },
  { id: 'creed', marca: 'Creed', nome: 'Aventus Cologne', url: '/models/creed_aventuscologne.glb', cor_nevoa: '#d5dcd8' },
  { id: 'initio', marca: 'Initio', nome: 'Oud for Greatness', url: '/models/initio_oudforgreatness.glb', cor_nevoa: '#d9b56a' },
  { id: 'crivelli', marca: 'Maison Crivelli', nome: 'Oud Maracujá', url: '/models/crivelli_oudmaracuja.glb', cor_nevoa: '#8fa8f0' },
  { id: 'mfk', marca: 'Maison Francis Kurkdjian', nome: 'Baccarat Rouge 540', url: '/models/mfk_baccaratrouge540.glb', cor_nevoa: '#f2c27a' },
  { id: 'nishane', marca: 'Nishane', nome: 'Hacivat', url: '/models/nishane_hacivat.glb', cor_nevoa: '#f1e6cf' },
  { id: 'pdm', marca: 'Parfums de Marly', nome: 'Delina', url: '/models/pdm_delina.glb', cor_nevoa: '#f6c6d4' },
  { id: 'sospiro', marca: 'Sospiro', nome: 'Vibrato', url: '/models/sospiro_vibrato.glb', cor_nevoa: '#3fbf9f' },
  { id: 'xerjoff', marca: 'Xerjoff', nome: 'Erba Pura', url: '/models/xerjoff_erbapura.glb', cor_nevoa: '#4cc6dc' },
]

export const FRASCOS = LISTA.map((f) => ({ ...f, url: asset(f.url) }))
