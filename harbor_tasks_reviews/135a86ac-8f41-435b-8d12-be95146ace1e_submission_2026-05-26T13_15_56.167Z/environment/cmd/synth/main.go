package main

import "fmt"

func main() {
	fmt.Println(DescribeProfiles(3))
}

func DescribeProfiles(n int) string {
	return fmt.Sprintf("profiles:%d", n)
}
