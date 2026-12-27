package demo;

public class Square extends Base {
    private double side;

    public Square(double side) {
        super("square");
        this.side = side;
    }

    @Override
    public double area() {
        return side * side;
    }

    @Override
    public String label() {
        return "square";
    }
}
