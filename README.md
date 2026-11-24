# Sublime Text Code Block Manager Plugin

A Sublime Text plugin that allows you to turn selected sections of text into code blocks with language-specific syntax highlighting and a distinct background.

## Features

- Create code blocks using supported programming languages.
- Extend existing code blocks.
- Change the language of existing code blocks.
- Remove code blocks.
- Preserve code blocks when reopening documents.
- Apply a distinct background to code blocks.
- Support multiple code blocks within the same document.

## Supported Languages

- Java
- JavaScript
- TypeScript
- Python
- C
- C++
- HTML
- CSS
- SQL
- JSON
- C#
- PHP
- Ruby
- Go
- Rust
- Bash
- YAML
- XML
- Markdown

## Requirements

- Sublime Text 4
- The appropriate language syntax definitions installed in Sublime Text.

## Installation

1. Download or clone this repository.
2. In Sublime Text, select **Preferences → Browse Packages**.
3. Open the `User` directory.
4. Copy the following files into the `User` directory:
    - `code_block_manager.py`
    - `CodeBlockManager.sublime-commands`
    - `CodeBlockManager.sublime-color-scheme`
5. Restart Sublime Text.

## Usage

Open the Command Palette with `Ctrl + Shift + P` and search for:

- Create Code Block
- Extend Code Block
- Change Code Block Language
- Remove Code Block

## Colour Scheme

This repository includes `CodeBlockManager.sublime-color-scheme`.

To activate it:

1. Open **Preferences → Select Color Scheme**.
2. Select **Code Block Manager**.

The colour scheme extends Sublime Text's built-in Mariana colour scheme and provides custom code-block backgrounds and syntax colours.