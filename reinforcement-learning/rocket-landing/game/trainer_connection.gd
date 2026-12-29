extends RefCounted
## Talks to Python over TCP. Every message is a plain list of 32-bit floats.

const FLOAT_SIZE = 4

var stream := StreamPeerTCP.new()


func _init(port: int) -> void:
	stream.connect_to_host("127.0.0.1", port)
	while stream.get_status() == StreamPeerTCP.STATUS_CONNECTING:
		stream.poll()
	stream.set_no_delay(true)


func send(values: PackedFloat32Array) -> void:
	stream.put_data(values.to_byte_array())


## Wait for `count` floats. Returns an empty array when Python closed the connection.
func receive(count: int) -> PackedFloat32Array:
	var result := stream.get_data(count * FLOAT_SIZE)
	if result[0] != OK:
		return PackedFloat32Array()
	return result[1].to_float32_array()
