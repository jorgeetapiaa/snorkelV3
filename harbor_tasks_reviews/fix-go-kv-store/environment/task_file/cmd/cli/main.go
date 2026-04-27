package main

import (
	"flag"
	"fmt"
	"net"
	"os"
	"strings"

	"kvstore/internal/protocol"
)

func main() {
	host := flag.String("h", "127.0.0.1", "server host")
	port := flag.Int("p", 6380, "server port")
	flag.Parse()

	args := flag.Args()
	if len(args) == 0 {
		fmt.Fprintln(os.Stderr, "usage: kvstore-cli [-h host] [-p port] COMMAND [args...]")
		os.Exit(1)
	}

	addr := fmt.Sprintf("%s:%d", *host, *port)
	conn, err := net.Dial("tcp", addr)
	if err != nil {
		fmt.Fprintf(os.Stderr, "error: could not connect to %s: %v\n", addr, err)
		os.Exit(1)
	}
	defer conn.Close()

	writer := protocol.NewWriter(conn)
	elems := make([]protocol.Value, len(args))
	for i, arg := range args {
		elems[i] = protocol.BulkString(arg)
	}
	writer.WriteValue(protocol.ArrayVal(elems))
	writer.Flush()

	reader := protocol.NewReader(conn)
	resp, err := reader.ReadValue()
	if err != nil {
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(1)
	}

	printValue(resp, 0)
}

func printValue(v protocol.Value, depth int) {
	indent := strings.Repeat("  ", depth)
	switch v.Type {
	case protocol.TypeSimpleString:
		fmt.Printf("%s%s\n", indent, v.Str)
	case protocol.TypeError:
		fmt.Fprintf(os.Stderr, "%s(error) %s\n", indent, v.Str)
	case protocol.TypeInteger:
		fmt.Printf("%s(integer) %d\n", indent, v.Num)
	case protocol.TypeBulkString:
		if v.IsNull {
			fmt.Printf("%s(nil)\n", indent)
		} else {
			fmt.Printf("%s\"%s\"\n", indent, v.Str)
		}
	case protocol.TypeArray:
		if v.IsNull {
			fmt.Printf("%s(empty array)\n", indent)
		} else {
			for i, elem := range v.Array {
				fmt.Printf("%s%d) ", indent, i+1)
				printValue(elem, depth)
			}
		}
	}
}
