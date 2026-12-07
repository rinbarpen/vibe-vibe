package main

import (
	"encoding/json"
	"errors"
	"log"
	"net/http"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strings"
	"sync"
	"time"
)

var version = "v1" // The verifier builds a separate v2 binary with -ldflags.
var key = regexp.MustCompile(`^[A-Za-z0-9-]{1,64}$`)

type inventory struct {
	Remaining int      `json:"remaining"`
	Reserved  []string `json:"reserved"`
}

func save(path string, state inventory) error {
	f, err := os.CreateTemp(filepath.Dir(path), ".inventory-*")
	if err != nil {
		return err
	}
	defer os.Remove(f.Name())
	if err = json.NewEncoder(f).Encode(state); err == nil {
		err = f.Sync()
	}
	if closeErr := f.Close(); err == nil {
		err = closeErr
	}
	if err != nil {
		return err
	}
	return os.Rename(f.Name(), path)
}

func reply(w http.ResponseWriter, status int, value any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	if err := json.NewEncoder(w).Encode(value); err != nil {
		log.Printf("write response: %v", err)
	}
}

func main() {
	const path = "/state/inventory.json"
	data, err := os.ReadFile(path)
	var state inventory
	switch {
	case errors.Is(err, os.ErrNotExist):
		state = inventory{Remaining: 3, Reserved: []string{}}
		if err := save(path, state); err != nil {
			log.Fatal(err)
		}
	case err != nil:
		log.Fatal(err)
	default:
		if err := json.Unmarshal(data, &state); err != nil {
			log.Fatal(err)
		}
	}
	var mu sync.Mutex
	mux := http.NewServeMux()
	mux.HandleFunc("/health", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodGet {
			reply(w, 405, map[string]string{"error": "method-not-allowed"})
			return
		}
		reply(w, 200, map[string]string{"version": version})
	})
	mux.HandleFunc("/state", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodGet {
			reply(w, 405, map[string]string{"error": "method-not-allowed"})
			return
		}
		mu.Lock()
		defer mu.Unlock()
		reply(w, 200, state)
	})
	mux.HandleFunc("/reserve/", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodPost {
			reply(w, 405, map[string]string{"error": "method-not-allowed"})
			return
		}
		id := strings.TrimPrefix(r.URL.Path, "/reserve/")
		if !key.MatchString(id) {
			reply(w, 400, map[string]string{"error": "invalid-id"})
			return
		}
		mu.Lock()
		defer mu.Unlock()
		if !slices.Contains(state.Reserved, id) {
			if state.Remaining == 0 {
				reply(w, 409, map[string]string{"error": "sold-out"})
				return
			}
			next := inventory{state.Remaining - 1, append(slices.Clone(state.Reserved), id)}
			if err := save(path, next); err != nil {
				log.Printf("persist reservation: %v", err)
				reply(w, 500, map[string]string{"error": "persist-failed"})
				return
			}
			state = next
		}
		result := map[string]string{"reservation_id": id}
		if version == "v2" {
			result["warehouse"] = "demo-warehouse" // v2-only additive wire field.
		}
		reply(w, 200, result)
	})
	server := &http.Server{Addr: ":8080", Handler: mux, ReadHeaderTimeout: 2 * time.Second}
	log.Fatal(server.ListenAndServe())
}
