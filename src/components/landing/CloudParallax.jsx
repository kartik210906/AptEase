import { motion, useReducedMotion, useScroll, useTransform } from 'framer-motion';
import cloudAsset from '../../assets/hero-clouds.png';

export default function CloudParallax({ target }) {
  const reduceMotion = useReducedMotion();
  const { scrollYProgress } = useScroll({ target, offset: ['start start', 'end start'] });
  const nearX = useTransform(scrollYProgress, [0, 1], [0, 230]);
  const nearY = useTransform(scrollYProgress, [0, 1], [0, 115]);
  const farX = useTransform(scrollYProgress, [0, 1], [0, -185]);
  const farY = useTransform(scrollYProgress, [0, 1], [0, 58]);
  const nearOpacity = useTransform(scrollYProgress, [0, .35, 1], [.34, .56, .12]);
  const farOpacity = useTransform(scrollYProgress, [0, .45, 1], [.2, .34, .08]);

  return <div className="hero-cloud-field" aria-hidden="true">
    <motion.img className="hero-cloud hero-cloud-near" src={cloudAsset} alt="" draggable="false" style={reduceMotion ? undefined : { x: nearX, y: nearY, opacity: nearOpacity }} />
    {!reduceMotion && <motion.img className="hero-cloud hero-cloud-far" src={cloudAsset} alt="" draggable="false" style={{ x: farX, y: farY, opacity: farOpacity }} />}
  </div>;
}
