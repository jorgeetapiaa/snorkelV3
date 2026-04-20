package tuilib

import (
	"fmt"
	"os"

	"github.com/mattn/go-isatty"
	"github.com/rivo/tview"
)

func DisplayBoard(content string) {
	if isatty.IsTerminal(os.Stdout.Fd()) {
		app := tview.NewApplication()
		box := tview.NewTextView().SetText(content)
		box.SetBorder(true).SetTitle(" Battleship ")
		done := make(chan struct{})
		go func() {
			app.QueueUpdateDraw(func() {
				app.Stop()
				close(done)
			})
		}()
		_ = app.SetRoot(box, true).Run()
		<-done
	}
	fmt.Println(content)
}
