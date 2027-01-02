
package com.enterprise.rag.service;

import java.time.Duration;

import org.springframework.stereotype.Service;

import io.github.bucket4j.Bandwidth;
import io.github.bucket4j.Bucket;
import io.github.bucket4j.Refill;
import io.github.bucket4j.distributed.proxy.ProxyManager;

import lombok.RequiredArgsConstructor;

@Service
@RequiredArgsConstructor
public class RateLimitService {

    private final ProxyManager<String> proxyManager;

    public Bucket resolveBucket(
            String key,
            long capacity,
            Duration refillDuration) {

        return proxyManager.builder()
                .build(key, () -> createConfiguration(capacity, refillDuration));
    }

    private io.github.bucket4j.BucketConfiguration createConfiguration(
            long capacity,
            Duration refillDuration) {

        Bandwidth limit = Bandwidth.builder()
                .capacity(capacity)
                .refillGreedy(capacity, refillDuration)
                .build();

        return io.github.bucket4j.BucketConfiguration.builder()
                .addLimit(limit)
                .build();
    }
}
