// Package cps implements the draft Idemify coordination protocol.
package cps

import (
	"bufio"
	"bytes"
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"regexp"
	"strings"
	"time"
	"unicode/utf8"
)

type Record struct {
	ID        string  `json:"record_id"`
	Key       string  `json:"key"`
	Kind      string  `json:"kind"`
	CreatedAt string  `json:"created_at"`
	ExpiresAt *string `json:"expires_at"`
	Payload   *string `json:"payload"`
}
type Grant struct {
	Record         Record `json:"record"`
	OwnershipToken string `json:"ownership_token"`
}
type Snapshot struct {
	Key      string   `json:"key"`
	Revision uint64   `json:"revision"`
	Records  []Record `json:"records"`
}
type Error struct {
	Status    int     `json:"-"`
	Code      string  `json:"code"`
	Survivors []Grant `json:"survivors"`
}

func (e *Error) Error() string { return fmt.Sprintf("CPS HTTP %d", e.Status) }

type Client struct {
	base, token string
	transport   http.Client
}

var uuid = regexp.MustCompile("^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$")
var secret = regexp.MustCompile("^[a-f0-9]{64}$")

func New(endpoint, namespace, token string) (*Client, error) {
	u, err := url.Parse(endpoint)
	if err != nil || u.Hostname() == "" || u.User != nil || u.RawQuery != "" || u.Fragment != "" || (u.Path != "" && u.Path != "/") || !uuid.MatchString(namespace) || token == "" {
		return nil, fmt.Errorf("invalid CPS configuration")
	}
	local := u.Hostname() == "localhost" || u.Hostname() == "127.0.0.1" || u.Hostname() == "::1"
	if u.Scheme != "https" && !(u.Scheme == "http" && local) {
		return nil, fmt.Errorf("HTTPS required outside loopback")
	}
	base := u.Scheme + "://" + u.Host + "/v0/namespaces/" + namespace + "/"
	return &Client{base, token, http.Client{CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}}, nil
}

func RetryKey() string {
	var key [32]byte
	if _, err := rand.Read(key[:]); err != nil {
		panic("CPS random source unavailable")
	}
	return hex.EncodeToString(key[:])
}

func (c *Client) send(ctx context.Context, route string, body any, status int, retry string, g *Grant) (*http.Response, error) {
	write := route != "watch" && route != "inspect"
	if write && !secret.MatchString(retry) {
		return nil, fmt.Errorf("invalid retry key")
	}
	if g != nil {
		if !uuid.MatchString(g.Record.ID) {
			return nil, fmt.Errorf("invalid record ID")
		}
		route = "records/" + g.Record.ID + "/" + route
	}
	var reader io.Reader
	// encoding/json silently replaces invalid UTF-8. Never change an opaque key.
	if values, ok := body.(fields); ok {
		for _, value := range values {
			switch v := value.(type) {
			case string:
				if !utf8.ValidString(v) {
					return nil, fmt.Errorf("invalid UTF-8 key")
				}
			case []string:
				for _, key := range v {
					if !utf8.ValidString(key) {
						return nil, fmt.Errorf("invalid UTF-8 batch key")
					}
				}
			case *string:
				if v != nil && !utf8.ValidString(*v) {
					return nil, fmt.Errorf("invalid UTF-8 payload")
				}
			}
		}
	}
	if body != nil {
		raw, err := json.Marshal(body)
		if err != nil {
			return nil, err
		}
		reader = bytes.NewReader(raw)
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, c.base+route, reader)
	if err != nil {
		return nil, err
	}
	req.Header.Set("Authorization", "Bearer "+c.token)
	req.Header.Set("Content-Type", "application/json")
	if write {
		req.Header.Set("Idempotency-Key", retry)
	}
	if g != nil {
		req.Header.Set("Ownership-Token", g.OwnershipToken)
	}
	resp, err := c.transport.Do(req)
	if err != nil {
		return nil, err
	}
	if resp.StatusCode != status {
		defer resp.Body.Close()
		e := &Error{Status: resp.StatusCode}
		if err = json.NewDecoder(resp.Body).Decode(e); err != nil {
			return nil, err
		}
		return nil, e
	}
	return resp, nil
}

func call[T any](ctx context.Context, c *Client, route string, body any, status int, retry string, g *Grant) (T, error) {
	var out T
	ctx, cancel := context.WithTimeout(ctx, 15*time.Second)
	defer cancel()
	resp, err := c.send(ctx, route, body, status, retry, g)
	if err != nil {
		return out, err
	}
	defer resp.Body.Close()
	if status != 204 {
		err = json.NewDecoder(resp.Body).Decode(&out)
	}
	return out, err
}

type fields = map[string]any

func (g Grant) valid(key, kind string) bool {
	return g.Record.Key == key && g.Record.Kind == kind &&
		uuid.MatchString(g.Record.ID) && secret.MatchString(g.OwnershipToken)
}


func (c *Client) Acquire(ctx context.Context, key string, ttl *int, retry string, payload *string) (Grant, error) {
	g, err := call[Grant](ctx, c, "locks", fields{"key": key, "ttl_seconds": ttl, "payload": payload}, 201, retry, nil)
	if err == nil && !g.valid(key, "exclusive") {
		return Grant{}, fmt.Errorf("invalid CPS grant")
	}
	return g, err
}
func (c *Client) AcquireMany(ctx context.Context, keys []string, ttl *int, retry string, payload *string) ([]Grant, error) {
	result, err := call[struct {
		Grants []Grant `json:"grants"`
	}](ctx, c, "lock-batches", fields{"keys": keys, "ttl_seconds": ttl, "payload": payload}, 201, retry, nil)
	if err != nil {
		return nil, err
	}
	if len(result.Grants) != len(keys) || len(keys) == 0 {
		return nil, fmt.Errorf("incomplete batch")
	}
	for i, g := range result.Grants {
		if !g.valid(keys[i], "exclusive") {
			return nil, fmt.Errorf("invalid batch member")
		}
	}
	return result.Grants, nil
}
func (c *Client) Declare(ctx context.Context, key string, ttl *int, retry string, payload *string) (Grant, error) {
	g, err := call[Grant](ctx, c, "activities", fields{"key": key, "ttl_seconds": ttl, "payload": payload}, 201, retry, nil)
	if err == nil && !g.valid(key, "activity") {
		return Grant{}, fmt.Errorf("invalid CPS grant")
	}
	return g, err
}
func (c *Client) Renew(ctx context.Context, g Grant, ttl *int, retry string) (Record, error) {
	return call[Record](ctx, c, "renew", fields{"ttl_seconds": ttl}, 200, retry, &g)
}
func (c *Client) Update(ctx context.Context, g Grant, payload *string, retry string) (Record, error) {
	return call[Record](ctx, c, "payload", fields{"payload": payload}, 200, retry, &g)
}
func (c *Client) Release(ctx context.Context, g Grant, retry string) error {
	_, err := call[struct{}](ctx, c, "release", nil, 204, retry, &g)
	return err
}
func (c *Client) Inspect(ctx context.Context, key string) (Snapshot, error) {
	return call[Snapshot](ctx, c, "inspect", fields{"key": key}, 200, "", nil)
}

// Watch calls visit for each full snapshot until it returns false or ctx ends.
func (c *Client) Watch(ctx context.Context, key string, visit func(Snapshot) bool) error {
	resp, err := c.send(ctx, "watch", fields{"key": key}, 200, "", nil)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	if !strings.HasPrefix(resp.Header.Get("Content-Type"), "text/event-stream") {
		return fmt.Errorf("expected SSE")
	}
	reader := bufio.NewReader(resp.Body)
	var event string
	var data []string
	for {
		raw, err := reader.ReadString('\n')
		if err != nil {
			return err
		}
		line := strings.TrimRight(raw, "\r\n")
		switch {
		case strings.HasPrefix(line, "event:"):
			event = strings.TrimSpace(line[6:])
		case strings.HasPrefix(line, "data:"):
			data = append(data, strings.TrimSpace(line[5:]))
		case line == "":
			if event == "snapshot" {
				var snapshot Snapshot
				if err := json.Unmarshal([]byte(strings.Join(data, "\n")), &snapshot); err != nil {
					return err
				}
				if !visit(snapshot) {
					return nil
				}
			}
			event = ""
			data = nil
		}
	}
}
