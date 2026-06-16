package com.acme.secretrepl.model;

/** Root anchor for a region's credential tree. */
public record RootAnchor(String name, SecretId secretId) {}
