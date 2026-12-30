package cps

import (
	"context"
	"errors"
	"os"
	"testing"
	"time"
)

func TestInterop(t *testing.T) {
	if os.Getenv("IDEMIFY_INTEROP") != "1" {
		t.Skip("requires conformance/cps/interoperability.py")
	}
	check := func(err error) {
		t.Helper()
		if err != nil {
			t.Fatal(err)
		}
	}
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	c, err := New(os.Getenv("CPS_URL"), os.Getenv("CPS_NAMESPACE"), os.Getenv("CPS_TOKEN"))
	check(err)
	key, ttl := os.Getenv("CPS_KEY"), 60
	_, err = c.Acquire(ctx, key, &ttl, RetryKey(), nil)
	var failure *Error
	if !errors.As(err, &failure) || failure.Status != 409 {
		t.Fatal("expected conflict")
	}
	retry := RetryKey()
	g, err := c.Declare(ctx, key, &ttl, retry, nil)
	check(err)
	again, err := c.Declare(ctx, key, &ttl, retry, nil)
	check(err)
	if again.Record.ID != g.Record.ID {
		t.Fatal("duplicate activity")
	}
	s, err := c.Inspect(ctx, key)
	check(err)
	if len(s.Records) != 2 {
		t.Fatal("expected lock and activity")
	}
	payload := "review"
	_, err = c.Update(ctx, g, &payload, RetryKey())
	check(err)
	_, err = c.Renew(ctx, g, &ttl, RetryKey())
	check(err)
	events := 0
	check(c.Watch(ctx, key, func(s Snapshot) bool {
		if len(s.Records) != 2-events {
			t.Fatal("unexpected snapshot")
		}
		events++
		if events == 1 {
			check(c.Release(ctx, g, RetryKey()))
		}
		return events < 2
	}))
	one, err := c.Acquire(ctx, "go", &ttl, RetryKey(), nil)
	check(err)
	check(c.Release(ctx, one, RetryKey()))
	keys, batch := []string{"go", "go2"}, RetryKey()
	grants, err := c.AcquireMany(ctx, keys, &ttl, batch, nil)
	check(err)
	check(c.Release(ctx, grants[0], RetryKey()))
	_, err = c.AcquireMany(ctx, keys, &ttl, batch, nil)
	if !errors.As(err, &failure) || failure.Status != 410 || len(failure.Survivors) != 1 {
		t.Fatal("missing recovery receipt")
	}
	check(c.Release(ctx, failure.Survivors[0], RetryKey()))
}
