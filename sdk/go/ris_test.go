package ris
import ("encoding/json";"os";"path/filepath";"testing")
func TestVectors(t *testing.T){
 paths,e:=filepath.Glob("../../registry-vectors/*.json");if e!=nil||len(paths)==0{t.Fatal("no vectors",e)}
 for _,path:=range paths{t.Run(filepath.Base(path),func(t *testing.T){checkSuite(t,path)})}
}
func checkSuite(t *testing.T,path string){
 var s struct {Selector struct{Taxonomy,Provider,Node string}; Cases []struct{Attributes map[string]string;Expected string;Error bool}}
 b,e:=os.ReadFile(path);if e!=nil{t.Fatal(e)};if e=json.Unmarshal(b,&s);e!=nil{t.Fatal(e)}
 r,e:=LoadRegistry("../../registry.json");if e!=nil{t.Fatal(e)}
 d,e:=r.Definition(s.Selector.Taxonomy,s.Selector.Provider,s.Selector.Node);if e!=nil{t.Fatal(e)}
 for _,c:=range s.Cases{dv,de:=d.Identify(c.Attributes);if c.Error{if x,ok:=de.(*RisError);!ok||x.Code!=InvalidAttributes{t.Fatal(de)}}else if de!=nil||dv!=c.Expected{t.Fatal(dv,de)};v,e:=r.Identify(s.Selector.Taxonomy,s.Selector.Provider,s.Selector.Node,c.Attributes);if c.Error {if e==nil{t.Fatal("expected error")}}else if e!=nil||v!=c.Expected{t.Fatalf("got %q %v, want %q",v,e,c.Expected)}}
}

func TestRegistry(t *testing.T){
 r,e:=LoadRegistry("../../registry.json");if e!=nil{t.Fatal(e)}
 v,e:=r.Identify("file","google.com","item",map[string]string{"file_id":"abc"});if e!=nil||v!="idemify:file/google.com/items/abc"{t.Fatal(v,e)}
 if _,e=r.Identify("unknown","","item",nil);e==nil{t.Fatal("expected unknown definition error")}
}

func TestSnapshotValidation(t *testing.T){
 b,e:=os.ReadFile("../../conformance/snapshot-validation.json");if e!=nil{t.Fatal(e)}
 var cases []struct{Name string;Snapshot json.RawMessage;Error bool};if e=json.Unmarshal(b,&cases);e!=nil{t.Fatal(e)}
 for _,c:=range cases{t.Run(c.Name,func(t *testing.T){r,e:=ParseRegistry(c.Snapshot);if c.Error{if e==nil{t.Fatal("expected rejection")};return};if e!=nil{t.Fatal(e)};if len(r.Selectors())!=1{t.Fatal("selector count")};d,e:=r.Definition("test","","item");if e!=nil||d.Description()!="Test resource"||d.Attributes()["id"].Description!="ID"{t.Fatal(d,e)};delete(d.Attributes(),"id");if v,e:=d.Identify(map[string]string{"id":"a/b"});e!=nil||v!="idemify:test/items/a%2Fb"{t.Fatal(v,e)};v,e:=r.Identify("test","","item",map[string]string{"id":"a/b"});if e!=nil||v!="idemify:test/items/a%2Fb"{t.Fatal(v,e)}})}
}

func TestRawJSON(t *testing.T){b,e:=os.ReadFile("../../conformance/snapshot-json.json");if e!=nil{t.Fatal(e)};var cases []struct{Name,JSON string;Error bool};if e=json.Unmarshal(b,&cases);e!=nil{t.Fatal(e)};for _,c:=range cases{t.Run(c.Name,func(t *testing.T){_,e:=ParseRegistry([]byte(c.JSON));if (e!=nil)!=c.Error{t.Fatal(e)}})}}

func TestErrorCodes(t *testing.T){r,e:=LoadRegistry("../../registry.json");if e!=nil{t.Fatal(e)};_,e=ParseRegistry([]byte("{}"));if x,ok:=e.(*RisError);!ok||x.Code!=InvalidSnapshot{t.Fatal(e)};_,e=r.Definition("unknown","","item");if x,ok:=e.(*RisError);!ok||x.Code!=UnknownDefinition{t.Fatal(e)};_,e=r.Identify("file","google.com","item",nil);if x,ok:=e.(*RisError);!ok||x.Code!=InvalidAttributes{t.Fatal(e)}}
