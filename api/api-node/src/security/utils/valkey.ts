import Valkey from 'iovalkey';
import config from '../../config.js';

const valkey = new Valkey(config.valkeyOptions);

export default valkey;
