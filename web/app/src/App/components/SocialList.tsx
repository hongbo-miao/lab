import type { Website } from '@/App/types/Website';
import '@/App/components/SocialList.css';

type Props = {
  websites: ReadonlyArray<Website>;
};

function SocialList(props: Props) {
  const { websites } = props;
  return (
    <>
      {websites.map((website) => {
        const { name, icon: Icon, url } = website;
        return (
          <div key={name} className="inline-flex items-center">
            <a className="hm-logo" href={url} target="_blank" rel="noopener noreferrer" aria-label={name}>
              <Icon size={28} stroke={1.75} aria-hidden="true" />
            </a>
          </div>
        );
      })}
    </>
  );
}

export default SocialList;
