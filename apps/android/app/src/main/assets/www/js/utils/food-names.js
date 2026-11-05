function foodNameWords(name) {

  return new Set(name.toLowerCase().replace(/-/g, " ").split(/\s+/).filter(Boolean).map(word => {
    if (word.endsWith("ies") && word.length > 4) {
      return `${word.slice(0, -3)}y`;
    }
    if (word.endsWith("oes") && word.length > 4) {
      return word.slice(0, -2);
    }
    if (word.endsWith("s") && !word.endsWith("ss") && word.length > 3) {
      return word.slice(0, -1);
    }
    return word;
  }));

}

export function isFoodNamed(foodName, preferenceName) {

  const wanted = foodNameWords(preferenceName);
  const words = foodNameWords(foodName);

  return wanted.size > 0 && [...wanted].every(word => words.has(word));

}
