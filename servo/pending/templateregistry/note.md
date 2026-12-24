**Don't construct custom elements inside a `<template>`.** The parser looked them up in the page's registry, but template contents belong to a document without one.
