import Image from 'next/image';
import type { ReactNode } from 'react';

type EditorialHeroProps = {
  title: string;
  description: string;
  image: string;
  imageAlt: string;
  children: ReactNode;
};

export function EditorialHero({ title, description, image, imageAlt, children }: EditorialHeroProps) {
  return (
    <section className="editorial-subhero dark-section">
      <div className="editorial-container editorial-subhero-layout">
        <div className="editorial-subhero-copy">
          <h1>{title}</h1>
          <p>{description}</p>
          {children}
        </div>
        <Image src={image} alt={imageAlt} width={1448} height={1086} sizes="(max-width: 800px) 100vw, 54vw" preload />
      </div>
    </section>
  );
}
