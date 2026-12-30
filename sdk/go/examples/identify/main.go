package main
import (
 "fmt"
 "log"
 "os"
 ris "github.com/emgould/idemify/sdk/go"
)
func main(){
 if len(os.Args)!=2{log.Fatal("snapshot path required")}
 r,e:=ris.LoadRegistry(os.Args[1]);if e!=nil{log.Fatal(e)}
 d,e:=r.Definition("file","google.com","item");if e!=nil{log.Fatal(e)}
 key,e:=d.Identify(map[string]string{"file_id":"abc"});if e!=nil{log.Fatal(e)}
 fmt.Println(key)
}
