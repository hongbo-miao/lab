type Props = {
  className?: string;
  size: number;
  stroke: number;
};

function TopHatIcon(props: Props) {
  const { className, size, stroke } = props;
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={stroke}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M7 16.5l-1 -11.5c0 -1 2.7 -1.5 6 -1.5s6 .5 6 1.5l-1 11.5" />
      <path d="M6.7 12.5c1.3 .6 3.2 .9 5.3 .9s4 -.3 5.3 -.9" />
      <path d="M7 16.2c-2 -.4 -3.4 -1.2 -4.5 -1.2c-.8 1.8 3.5 5 9.5 5s10.3 -3.2 9.5 -5c-1.1 0 -2.5 .8 -4.5 1.2" />
    </svg>
  );
}

export default TopHatIcon;
