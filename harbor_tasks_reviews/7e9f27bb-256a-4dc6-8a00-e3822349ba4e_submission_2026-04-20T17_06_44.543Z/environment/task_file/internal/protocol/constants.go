package protocol

const (
	TypeSimpleString byte = '+'
	TypeError        byte = '-'
	TypeInteger      byte = ':'
	TypeBulkString   byte = '$'
	TypeArray        byte = '*'

	CRLF = "\r\n"

	CmdPing    = "PING"
	CmdSet     = "SET"
	CmdGet     = "GET"
	CmdDel     = "DEL"
	CmdExists  = "EXISTS"
	CmdExpire  = "EXPIRE"
	CmdTTL     = "TTL"
	CmdKeys    = "KEYS"
	CmdDbsize  = "DBSIZE"
	CmdFlushdb = "FLUSHDB"
	CmdMulti   = "MULTI"
	CmdExec    = "EXEC"
	CmdDiscard = "DISCARD"
	CmdInfo    = "INFO"
	CmdMset    = "MSET"
	CmdMget    = "MGET"

	ErrUnknownCmd   = "ERR unknown command"
	ErrWrongArgs    = "ERR wrong number of arguments"
	ErrNotInMulti   = "ERR EXEC without MULTI"
	ErrNestedMulti  = "ERR MULTI calls can not be nested"
	ErrSyntax       = "ERR syntax error"
	ErrNotAnInteger = "ERR value is not an integer or out of range"
)
